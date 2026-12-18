"""Deterministic B2B lead rubric.

Maximum score is 100. Tiers: hot >= 75, warm >= 45, otherwise cold.
The local LLM may replace this score only when it stays within LLM_TOLERANCE
points (see accept()). Outside that band the rubric score is the one that routes.
"""
from __future__ import annotations

import re
from typing import Any

HOT_MIN = 75
WARM_MIN = 45
LLM_TOLERANCE = 15

FREEMAIL = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.uk", "hotmail.com",
    "outlook.com", "live.com", "icloud.com", "aol.com", "proton.me", "protonmail.com",
}
DISPOSABLE = {
    "mailinator.com", "guerrillamail.com", "tempmail.com", "10minutemail.com",
    "yopmail.com", "trashmail.com", "discard.email",
}

# Longer phrases first so "vice president" wins over a shorter token.
DECISION = (
    "managing director", "vice president", "co-founder", "cofounder", "head of",
    "founder", "owner", "president", "director", "partner", "chief",
    "ceo", "cto", "cfo", "coo", "cmo", "vp",
)
INFLUENCER = ("manager", "supervisor", "consultant", "principal", "lead")
PRACTITIONER = ("engineer", "developer", "analyst", "specialist", "coordinator", "associate")
LOW_AUTHORITY = ("job seeker", "jobseeker", "student", "intern", "unemployed")

STRONG_NEED = (
    "salesforce", "hubspot", "automation", "workflow", "integration", "pipeline",
    "webhook", "slack", "n8n", "crm",
)
WEAK_NEED = ("software", "platform", "system", "tool", "help")
NEGATIVE_NEED = (
    "internship application", "job application", "crypto airdrop", "class project",
    "guest post", "seo service", "backlinks", "backlink", "homework", "assignment", "casino",
    "viagra", "hire me",
)

TIMELINE_PHRASES = (
    (20, ("as soon as possible", "right away", "this month", "this week", "30 days",
          "immediately", "immediate", "urgent", "asap")),
    (14, ("this quarter", "next month", "90 days", "q1", "q2", "q3", "q4")),
    (8, ("six months", "6 months", "this year", "next year")),
    (3, ("just looking", "maybe later", "no rush", "not sure", "exploring", "someday")),
)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def tier_for(score: int) -> str:
    if score >= HOT_MIN:
        return "hot"
    if score >= WARM_MIN:
        return "warm"
    return "cold"


def _norm(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def contains(text: str, phrase: str) -> bool:
    """Word-boundary match so 'intern' does not fire inside 'internal'."""
    return re.search(r"\b" + re.escape(phrase) + r"\b", text, flags=re.IGNORECASE) is not None


def parse_budget(value: Any) -> tuple[int, str]:
    """Return (points, kind). kind is amount, explicit_zero, or unknown."""
    if value is None or isinstance(value, bool):
        return 5, "unknown"
    if isinstance(value, (int, float)):
        number = float(value)
        if number <= 0:
            return 0, "explicit_zero"
        return _budget_points(number), "amount"
    text = _norm(value).lower()
    if text in ("", "unknown", "n/a", "na", "unsure", "not sure", "tbd"):
        return 5, "unknown"
    if text in ("0", "0.0", "none", "no", "zero", "free", "free only") or "no budget" in text:
        return 0, "explicit_zero"
    match = re.search(r"(\d+(?:\.\d+)?)\s*([km])?\b", text.replace(",", ""))
    if not match:
        return 5, "unknown"
    number = float(match.group(1))
    suffix = (match.group(2) or "").lower()
    if suffix == "k":
        number *= 1000
    elif suffix == "m":
        number *= 1_000_000
    if number <= 0:
        return 0, "explicit_zero"
    return _budget_points(number), "amount"


def _budget_points(number: float) -> int:
    if number >= 25000:
        return 25
    if number >= 8000:
        return 18
    if number >= 2000:
        return 12
    if number > 0:
        return 6
    return 0


def authority(role: Any) -> tuple[int, str, bool]:
    text = _norm(role).lower()
    if not text:
        return 6, "missing", False
    for phrase in LOW_AUTHORITY:
        if contains(text, phrase):
            return 2, "low", True
    for phrase in DECISION:
        if contains(text, phrase):
            return 25, "decision", False
    for phrase in INFLUENCER:
        if contains(text, phrase):
            return 15, "influencer", False
    for phrase in PRACTITIONER:
        if contains(text, phrase):
            return 8, "practitioner", False
    return 6, "other", False


def need_fit(need: Any) -> tuple[int, str, bool]:
    text = _norm(need).lower()
    if not text:
        return 4, "empty", False
    if any(contains(text, phrase) for phrase in NEGATIVE_NEED):
        return 0, "disqualified", True
    strong = [phrase for phrase in STRONG_NEED if contains(text, phrase)]
    if len(strong) >= 2:
        return 20, "strong", False
    if len(strong) == 1:
        return 14, "one_strong", False
    if any(contains(text, phrase) for phrase in WEAK_NEED):
        return 8, "weak", False
    return 6, "unspecified", False


def timeline_points(timeline: Any) -> tuple[int, str]:
    text = _norm(timeline).lower()
    if not text:
        return 6, "unknown"
    ranked = sorted(
        ((phrase, points) for points, group in TIMELINE_PHRASES for phrase in group),
        key=lambda item: len(item[0]),
        reverse=True,
    )
    for phrase, points in ranked:
        if contains(text, phrase):
            return points, phrase
    return 6, "unrecognized"


def company_points(company: Any, email: str) -> tuple[int, str, bool]:
    domain = email.split("@", 1)[1].lower() if "@" in email else ""
    if domain in DISPOSABLE:
        return 0, "disposable_domain", True
    if _norm(company):
        return 10, "named_company", False
    if domain and domain not in FREEMAIL:
        return 7, "work_email", False
    return 2, "freemail", False


def validate_lead(lead: dict) -> list[str]:
    errors: list[str] = []
    name = _norm(lead.get("name"))
    email = _norm(lead.get("email")).lower()
    if len(name) < 2:
        errors.append("name is required (at least 2 characters)")
    elif len(name) > 80:
        errors.append("name is too long")
    if not email:
        errors.append("email is required")
    elif len(email) > 120 or not EMAIL_RE.match(email):
        errors.append("email is not a valid address")
    if len(_norm(lead.get("company"))) > 120:
        errors.append("company is too long")
    if len(_norm(lead.get("role"))) > 80:
        errors.append("role is too long")
    if len(_norm(lead.get("need"))) > 2000:
        errors.append("need is too long")
    if len(_norm(lead.get("timeline"))) > 80:
        errors.append("timeline is too long")
    if len(_norm(lead.get("source"))) > 40:
        errors.append("source is too long")
    return errors


def score_lead(lead: dict) -> dict:
    """Score one lead. Invalid leads return ok=False and do not invent a tier."""
    errors = validate_lead(lead)
    if errors:
        return {"ok": False, "status": "invalid", "errors": errors}
    email = _norm(lead.get("email")).lower()
    auth_pts, auth_label, low = authority(lead.get("role"))
    budget_pts, budget_kind = parse_budget(lead.get("budget_usd"))
    time_pts, time_label = timeline_points(lead.get("timeline"))
    need_pts, need_label, disqualified = need_fit(lead.get("need"))
    comp_pts, comp_label, disposable = company_points(lead.get("company"), email)
    raw = auth_pts + budget_pts + time_pts + need_pts + comp_pts
    penalties: list[dict] = []
    score = raw
    if low:
        penalties.append({"code": "low_authority", "points": -15})
        score -= 15
    if disqualified:
        penalties.append({"code": "disqualified_need", "points": -30})
        score -= 30
    if disposable:
        penalties.append({"code": "disposable_email", "points": -25})
        score -= 25
    if disqualified:
        score = min(score, 39)
    if disposable:
        score = min(score, 74)
    score = max(0, min(100, score))
    factors = {
        "authority": {"points": auth_pts, "label": auth_label, "max": 25},
        "budget": {"points": budget_pts, "label": budget_kind, "max": 25},
        "timeline": {"points": time_pts, "label": time_label, "max": 20},
        "need": {"points": need_pts, "label": need_label, "max": 20},
        "company": {"points": comp_pts, "label": comp_label, "max": 10},
    }
    reasons = [
        f"Authority is {auth_label} ({auth_pts}/25).",
        f"Budget signal is {budget_kind} ({budget_pts}/25).",
        f"Timeline signal is {time_label} ({time_pts}/20).",
        f"Need fit is {need_label} ({need_pts}/20).",
        f"Company signal is {comp_label} ({comp_pts}/10).",
    ]
    for penalty in penalties:
        reasons.append(f"Penalty {penalty['code']} ({penalty['points']}).")
    if disqualified:
        reasons.append("Disqualifying language caps the score at 39 so a fake budget cannot buy a hot tier.")
    if disposable:
        reasons.append("A disposable email address cannot score as hot (cap 74).")
    return {
        "ok": True,
        "status": "qualified",
        "score": score,
        "tier": tier_for(score),
        "raw": raw,
        "factors": factors,
        "penalties": penalties,
        "reasons": reasons,
        "disqualified": disqualified,
        "disposable": disposable,
        "email": email,
    }


def accept(rubric_score: int, llm_score: Any, llm_ok: bool, tolerance: int = LLM_TOLERANCE) -> dict:
    """Pick the score that routes. A parsed LLM score is used only inside the tolerance band."""
    rubric_tier = tier_for(int(rubric_score))
    fallback = {
        "score": int(rubric_score),
        "tier": rubric_tier,
        "source": "rubric",
        "review_required": False,
    }
    if not llm_ok or llm_score is None:
        return fallback
    try:
        parsed = int(round(float(llm_score)))
    except (TypeError, ValueError):
        fallback["review_required"] = True
        return fallback
    if parsed < 0 or parsed > 100:
        fallback["review_required"] = True
        return fallback
    if abs(parsed - int(rubric_score)) <= int(tolerance):
        return {
            "score": parsed,
            "tier": tier_for(parsed),
            "source": "llm",
            "review_required": False,
        }
    fallback["review_required"] = True
    return fallback
