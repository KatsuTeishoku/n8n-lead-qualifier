#!/usr/bin/env python3
"""Hybrid-mode benchmark against the running app. Uses the local Ollama model."""
from __future__ import annotations

import json
import os
import time
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BASE = os.environ.get("VERIFY_BASE", "http://127.0.0.1:8096")
IDS = ("A", "B", "C", "E", "F", "N")


def post(path: str, body: dict, timeout: int = 150):
    data = json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as response:
        payload = json.loads(response.read().decode())
    return payload, (time.perf_counter() - started) * 1000


def main() -> None:
    rows = {row["id"]: row for row in json.load(open(os.path.join(ROOT, "samples", "labeled-leads.json"), encoding="utf-8"))}
    post("/api/reset", {})
    results = []
    for lead_id in IDS:
        lead = dict(rows[lead_id]["lead"])
        lead["score_mode"] = "hybrid"
        body, ms = post("/api/qualify-and-route", lead)
        llm = body.get("llm") or {}
        accepted = body.get("accepted") or {}
        rubric = body.get("rubric") or {}
        results.append({
            "id": lead_id,
            "rubric_score": rubric.get("score"),
            "rubric_tier": rubric.get("tier"),
            "llm_status": llm.get("status"),
            "llm_score": llm.get("score"),
            "llm_tier": llm.get("tier"),
            "llm_ms": llm.get("latency_ms"),
            "accepted_score": accepted.get("score"),
            "accepted_tier": accepted.get("tier"),
            "source": accepted.get("source"),
            "review_required": accepted.get("review_required"),
            "wall_ms": round(ms, 1),
            "slack_posted": (body.get("slack") or {}).get("posted"),
            "hubspot_action": (body.get("hubspot") or {}).get("action"),
            "reasons": llm.get("reasons"),
            "error": llm.get("error"),
        })
        print(f"{lead_id} rubric {rubric.get('score')}/{rubric.get('tier')} llm {llm.get('status')} {llm.get('score')} -> {accepted.get('source')} {accepted.get('score')}/{accepted.get('tier')} {ms:.0f} ms")
    parsed = [row for row in results if row["llm_status"] == "ok"]
    agree = [row for row in parsed if row["llm_score"] is not None and abs(row["llm_score"] - row["rubric_score"]) <= 15]
    same_tier = [row for row in parsed if row["llm_tier"] == row["rubric_tier"]]
    lat = sorted(row["llm_ms"] for row in parsed if isinstance(row["llm_ms"], (int, float)))
    summary = {
        "model": "qwen2.5:3b",
        "n": len(results),
        "parsed": len(parsed),
        "within_15": len(agree),
        "same_tier_label": len(same_tier),
        "routed_by_llm": sum(1 for row in results if row["source"] == "llm"),
        "routed_by_rubric": sum(1 for row in results if row["source"] == "rubric"),
        "review_required": sum(1 for row in results if row["review_required"]),
        "llm_ms_mean": round(sum(lat) / len(lat), 1) if lat else None,
        "llm_ms_max": round(lat[-1], 1) if lat else None,
        "rows": results,
    }
    out = os.path.join(ROOT, "test-evidence", "llm-benchmark.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(summary, open(out, "w", encoding="utf-8"), indent=2)
    print(json.dumps({k: summary[k] for k in summary if k != "rows"}))


if __name__ == "__main__":
    main()
