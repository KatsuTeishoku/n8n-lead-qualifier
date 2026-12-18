"""Lead qualifier API used by the demo form and by the n8n workflow."""
from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import adapters
import llm_client
import routing
import scorer
from store import Store

VERSION = "1.0.0"
MAX_BODY = 20_000
DATA_PATH = os.environ.get("DATA_PATH", "/data/leads.db")
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

app = FastAPI(title="AI Lead Qualifier", version=VERSION, docs_url=None, redoc_url=None)
db = Store(DATA_PATH)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method in ("POST", "PUT", "PATCH"):
        body = await request.body()
        if len(body) > MAX_BODY:
            return JSONResponse({"ok": False, "status": "invalid", "errors": ["payload too large"]}, status_code=413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Robots-Tag"] = "noindex"
    response.headers["Cache-Control"] = "no-store"
    return response


def _authorized(x_api_key: str | None) -> None:
    expected = os.environ.get("LEAD_API_KEY", "").strip()
    if expected and (x_api_key or "") != expected:
        raise HTTPException(status_code=401, detail="unauthorized")


def _mode(body: dict) -> str:
    requested = str(body.get("score_mode") or os.environ.get("QUALIFY_MODE", "hybrid")).strip().lower()
    if requested not in ("hybrid", "rubric", "llm"):
        return "hybrid"
    return requested


def qualify_payload(body: dict) -> dict:
    """Score a lead. score_mode=rubric skips Ollama so the routing tests stay deterministic."""
    lead = routing.public_lead(body)
    mode = _mode(body)
    result = scorer.score_lead(lead)
    if not result["ok"]:
        db.add_qualification(lead.get("email") or "", lead, result, None)
        return {"ok": False, "status": "invalid", "errors": result["errors"], "lead": lead}
    llm = llm_client.score_with_llm(lead, result["score"], result["tier"], enabled=(mode != "rubric"))
    if mode == "llm" and not llm.get("ok"):
        accepted = scorer.accept(result["score"], None, False)
        accepted["source"] = "rubric_fallback"
        accepted["review_required"] = True
    else:
        tolerance = int(os.environ.get("LLM_TOLERANCE", str(scorer.LLM_TOLERANCE)))
        accepted = scorer.accept(result["score"], llm.get("score"), bool(llm.get("ok")), tolerance)
    reasons = llm.get("reasons") if accepted["source"] == "llm" and llm.get("reasons") else result["reasons"]
    db.add_qualification(lead["email"], lead, result, accepted)
    return {
        "ok": True,
        "status": "qualified",
        "version": VERSION,
        "lead": lead,
        "rubric": {
            "score": result["score"],
            "tier": result["tier"],
            "raw": result["raw"],
            "factors": result["factors"],
            "penalties": result["penalties"],
        },
        "llm": {key: llm.get(key) for key in ("status", "score", "tier", "reasons", "next_action", "latency_ms", "model", "error") if key in llm or llm.get(key) is not None},
        "accepted": accepted,
        "review_required": accepted["review_required"],
        "reasons": reasons,
    }


@app.get("/livez")
def livez() -> dict:
    return {"status": "ok"}


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "version": VERSION,
        "qualify_mode": os.environ.get("QUALIFY_MODE", "hybrid"),
        "ollama": "up" if llm_client.ollama_up() else "down",
        "ollama_model": os.environ.get("OLLAMA_MODEL", "qwen2.5:3b"),
        "hubspot": adapters.hubspot_mode(),
        "slack": adapters.slack_mode(),
        "llm_tolerance": int(os.environ.get("LLM_TOLERANCE", str(scorer.LLM_TOLERANCE))),
        "tiers": {"hot_min": scorer.HOT_MIN, "warm_min": scorer.WARM_MIN},
    }


@app.get("/")
def index() -> FileResponse:
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.post("/api/qualify")
async def qualify(request: Request, x_api_key: str | None = Header(default=None)) -> Any:
    _authorized(x_api_key)
    body = await request.json()
    if not isinstance(body, dict):
        return JSONResponse({"ok": False, "status": "invalid", "errors": ["JSON object required"]}, status_code=400)
    return qualify_payload(body)


@app.post("/api/hubspot/contacts")
async def hubspot_contacts(request: Request, x_api_key: str | None = Header(default=None)) -> Any:
    _authorized(x_api_key)
    body = await request.json()
    lead = body.get("lead") if isinstance(body, dict) else None
    accepted = body.get("accepted") if isinstance(body, dict) else None
    if not isinstance(lead, dict) or not isinstance(accepted, dict) or accepted.get("tier") not in ("hot", "warm", "cold"):
        return JSONResponse({"ok": False, "error": "lead and accepted.tier are required"}, status_code=400)
    reasons = body.get("reasons") if isinstance(body.get("reasons"), list) else []
    accepted = dict(accepted)
    accepted["review_required"] = bool(body.get("review_required") or accepted.get("review_required"))
    return adapters.upsert_contact(db, routing.public_lead(lead), accepted, [str(item) for item in reasons])


@app.post("/api/slack/notify")
async def slack_notify(request: Request, x_api_key: str | None = Header(default=None)) -> Any:
    _authorized(x_api_key)
    body = await request.json()
    lead = body.get("lead") if isinstance(body, dict) else None
    accepted = body.get("accepted") if isinstance(body, dict) else None
    if not isinstance(lead, dict) or not isinstance(accepted, dict) or accepted.get("tier") not in ("hot", "warm", "cold"):
        return JSONResponse({"ok": False, "error": "lead and accepted.tier are required"}, status_code=400)
    contact_id = str(body.get("contact_id") or "")
    accepted = dict(accepted)
    accepted["review_required"] = bool(body.get("review_required") or accepted.get("review_required"))
    return adapters.notify(db, routing.public_lead(lead), accepted, contact_id)


@app.post("/api/qualify-and-route")
async def qualify_and_route(request: Request, x_api_key: str | None = Header(default=None)) -> Any:
    """One call for the demo form. n8n uses /api/qualify, then HubSpot, then Slack as separate nodes."""
    _authorized(x_api_key)
    body = await request.json()
    if not isinstance(body, dict):
        return JSONResponse({"ok": False, "status": "invalid", "errors": ["JSON object required"]}, status_code=400)
    qualified = qualify_payload(body)
    if not qualified.get("ok"):
        return JSONResponse(qualified, status_code=422)
    hubspot = adapters.upsert_contact(db, qualified["lead"], qualified["accepted"], qualified["reasons"])
    if not hubspot.get("ok"):
        qualified["hubspot"] = hubspot
        qualified["slack"] = {"ok": False, "posted": False, "destination": "not_sent", "text": ""}
        return JSONResponse(qualified, status_code=502)
    slack = adapters.notify(db, qualified["lead"], qualified["accepted"], hubspot.get("contact_id", ""))
    qualified["status"] = "routed"
    qualified["hubspot"] = hubspot
    qualified["slack"] = slack
    return qualified


@app.get("/api/stats")
def stats(x_api_key: str | None = Header(default=None)) -> dict:
    _authorized(x_api_key)
    return db.stats()


@app.get("/api/leads")
def leads(x_api_key: str | None = Header(default=None)) -> dict:
    _authorized(x_api_key)
    return {"leads": db.recent(12)}


@app.post("/api/reset")
def reset(x_api_key: str | None = Header(default=None)) -> dict:
    _authorized(x_api_key)
    if os.environ.get("ALLOW_RESET", "0") != "1":
        raise HTTPException(status_code=403, detail="reset disabled")
    db.reset()
    return {"ok": True}
