#!/usr/bin/env python3
"""HTTP verification of the running qualifier. Rubric mode, so it does not wait on the LLM.

Usage inside the container:
  python /app/verify_http.py
Usage on the host (app published on localhost:8096):
  py -3 scripts/verify_http.py --base http://127.0.0.1:8096 --out test-evidence/verify-http.json
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def samples_path() -> str:
    for candidate in (os.path.join(ROOT, "samples", "labeled-leads.json"), "/samples/labeled-leads.json"):
        if os.path.isfile(candidate):
            return candidate
    raise SystemExit("labeled-leads.json not found")


def call(base: str, method: str, path: str, body: dict | None = None, timeout: int = 60):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode()
            code = response.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        code = exc.code
    elapsed = (time.perf_counter() - started) * 1000
    try:
        parsed = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        parsed = {"raw": raw[:300]}
    return code, parsed, elapsed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default=os.environ.get("VERIFY_BASE", "http://127.0.0.1:8096"))
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    rows = json.load(open(samples_path(), encoding="utf-8"))
    checks = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))

    print(f"== HTTP verify {args.base} ==")
    code, health, _ = call(args.base, "GET", "/api/health")
    check("health is ok", code == 200 and health.get("status") == "ok", f"v{health.get('version')} hubspot={health.get('hubspot')} slack={health.get('slack')}")
    code, reset, _ = call(args.base, "POST", "/api/reset", {})
    check("reset allowed on this local stack", code == 200 and reset.get("ok") is True, f"HTTP {code}")

    latencies = []
    created = {}
    for row in rows:
        payload = dict(row["lead"])
        payload["score_mode"] = "rubric"
        code, body, ms = call(args.base, "POST", "/api/qualify-and-route", payload)
        latencies.append(ms)
        ok = (
            code == 200
            and body.get("status") == "routed"
            and body.get("accepted", {}).get("score") == row["expected_score"]
            and body.get("accepted", {}).get("tier") == row["expected_tier"]
            and body.get("accepted", {}).get("source") == "rubric"
            and body.get("hubspot", {}).get("ok") is True
        )
        tier = row["expected_tier"]
        if tier in ("hot", "warm"):
            ok = ok and body.get("slack", {}).get("posted") is True
        else:
            ok = ok and body.get("slack", {}).get("posted") is False and body.get("slack", {}).get("destination") == "skipped"
        created[row["id"]] = body.get("hubspot", {}).get("contact_id")
        check(f"{row['id']} {tier} {row['expected_score']}", ok, f"HTTP {code} got {body.get('accepted', {}).get('score')}/{body.get('accepted', {}).get('tier')} {ms:.0f} ms")

    again = dict(rows[0]["lead"])
    again["score_mode"] = "rubric"
    code, body, ms = call(args.base, "POST", "/api/qualify-and-route", again)
    check(
        "duplicate email updates the same CRM contact",
        code == 200 and body.get("hubspot", {}).get("action") == "updated" and body.get("hubspot", {}).get("contact_id") == created.get("A"),
        f"{body.get('hubspot', {}).get('action')} {body.get('hubspot', {}).get('contact_id')}",
    )
    code, body, _ = call(args.base, "POST", "/api/qualify-and-route", {"name": "Ana", "email": "not-an-email", "score_mode": "rubric"})
    check("invalid email is rejected", code == 422 and body.get("status") == "invalid", f"HTTP {code}")
    code, body, _ = call(args.base, "POST", "/api/qualify", {"name": "", "email": "a@b.co", "score_mode": "rubric"})
    check("qualify keeps invalid leads on HTTP 200 for the n8n switch", code == 200 and body.get("status") == "invalid", f"HTTP {code}")
    big = {"name": "Big Payload", "email": "big@example.com", "need": "x" * 21000}
    code, body, _ = call(args.base, "POST", "/api/qualify", big)
    check("oversized payload is rejected", code == 413, f"HTTP {code}")

    code, stats, _ = call(args.base, "GET", "/api/stats")
    qualified = stats.get("qualified")
    check("stats count the labeled set plus the duplicate", qualified == len(rows) + 1, f"qualified={qualified}")
    latencies.sort()
    summary = {
        "base": args.base,
        "passed": sum(1 for item in checks if item["ok"]),
        "failed": sum(1 for item in checks if not item["ok"]),
        "total": len(checks),
        "labeled": len(rows),
        "latency_ms": {
            "n": len(latencies),
            "mean": round(sum(latencies) / len(latencies), 2) if latencies else None,
            "p95": round(latencies[max(0, int(len(latencies) * 0.95) - 1)], 2) if latencies else None,
            "max": round(latencies[-1], 2) if latencies else None,
        },
        "health": health,
        "stats": stats,
        "checks": checks,
    }
    print(f"== RESULT: {summary['passed']}/{summary['total']} passed, {summary['failed']} failed ==")
    print("VERIFY_JSON:" + json.dumps(summary))
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2)
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
