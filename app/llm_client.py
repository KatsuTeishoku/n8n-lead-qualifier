"""Local Ollama chat call. The qualifier still routes if this is down."""
from __future__ import annotations

import json
import os
import time
from typing import Any

import httpx

SYSTEM = (
    "You qualify one inbound B2B lead for a studio that builds n8n automations, "
    "HubSpot routing, and Slack alerts. Reply with JSON only. Keys: "
    "score (integer 0-100), tier (hot, warm, or cold), reasons (array of 3 short strings), "
    "next_action (one short string). hot means score >= 75. warm means score >= 45. "
    "Otherwise cold. Do not invent a budget, a company, or authority that the lead does not state."
)


def ollama_up(timeout: float = 2.0) -> bool:
    base = os.environ.get("OLLAMA_BASE_URL", "").strip().rstrip("/")
    if not base:
        return False
    try:
        response = httpx.get(f"{base}/api/tags", timeout=timeout)
        return response.status_code == 200
    except Exception:
        return False


def score_with_llm(lead: dict, rubric_score: int, rubric_tier: str, enabled: bool = True) -> dict[str, Any]:
    if not enabled:
        return {"status": "skipped", "ok": False}
    base = os.environ.get("OLLAMA_BASE_URL", "").strip().rstrip("/")
    model = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b").strip()
    if not base:
        return {"status": "skipped", "ok": False}
    user = (
        f"Audit rubric score: {rubric_score} ({rubric_tier}). "
        "Use it as a check. If you disagree, stay inside the evidence.\n"
        f"Lead:\n{json.dumps(lead, ensure_ascii=False)}"
    )
    started = time.perf_counter()
    try:
        response = httpx.post(
            f"{base}/api/chat",
            json={
                "model": model,
                "stream": False,
                "format": "json",
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": user},
                ],
                "options": {"temperature": 0},
            },
            timeout=float(os.environ.get("LLM_TIMEOUT_S", "90")),
        )
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        if response.status_code >= 400:
            return {"status": "error", "ok": False, "latency_ms": elapsed_ms, "error": f"HTTP {response.status_code}"}
        content = (response.json().get("message") or {}).get("content") or ""
        parsed = json.loads(content)
        score = int(round(float(parsed["score"])))
        reasons = [str(item) for item in (parsed.get("reasons") or [])][:4]
        return {
            "status": "ok",
            "ok": True,
            "score": score,
            "tier": str(parsed.get("tier") or ""),
            "reasons": reasons,
            "next_action": str(parsed.get("next_action") or "")[:240],
            "latency_ms": elapsed_ms,
            "model": model,
        }
    except Exception as exc:  # noqa: BLE001
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        return {"status": "error", "ok": False, "latency_ms": elapsed_ms, "error": type(exc).__name__}
