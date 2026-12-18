"""CRM and Slack payload builders. Pure functions: no network and no secrets."""
from __future__ import annotations

from typing import Any

LIFECYCLE = {"hot": "opportunity", "warm": "lead", "cold": "subscriber"}
LEAD_STATUS = {"hot": "OPEN", "warm": "NEW", "cold": "UNQUALIFIED"}


def split_name(name: str) -> tuple[str, str]:
    parts = [part for part in (name or "").split() if part]
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])


def hubspot_properties(lead: dict, accepted: dict) -> dict:
    first, last = split_name(str(lead.get("name") or ""))
    tier = accepted["tier"]
    props = {
        "email": str(lead.get("email") or "").strip().lower(),
        "firstname": first,
        "lastname": last,
        "lifecyclestage": LIFECYCLE[tier],
        "hs_lead_status": LEAD_STATUS[tier],
    }
    company = str(lead.get("company") or "").strip()
    role = str(lead.get("role") or "").strip()
    if company:
        props["company"] = company
    if role:
        props["jobtitle"] = role
    return props


def qualification_note(lead: dict, accepted: dict, reasons: list[str]) -> str:
    lines = [
        f"Lead qualifier {accepted['tier'].upper()} {accepted['score']}/100 via {accepted['source']}.",
        f"Review required: {'yes' if accepted.get('review_required') else 'no'}.",
        f"Need: {str(lead.get('need') or '').strip()[:500]}",
    ]
    lines.extend(reasons[:8])
    return "\n".join(lines)[:4000]


def should_notify(tier: str) -> bool:
    return tier in ("hot", "warm")


def slack_text(lead: dict, accepted: dict, contact_id: str) -> str:
    budget = lead.get("budget_usd")
    budget_text = "unknown" if budget in (None, "") else str(budget)
    company = str(lead.get("company") or "").strip() or "no company"
    need = " ".join(str(lead.get("need") or "").split())[:280]
    review = " · review required" if accepted.get("review_required") else ""
    return (
        f"[{accepted['tier'].upper()}] {accepted['score']}/100 · {lead.get('name')} · {company} · {lead.get('email')}\n"
        f"Role: {lead.get('role') or '—'} · Budget: {budget_text} · Timeline: {lead.get('timeline') or 'unknown'}\n"
        f"Need: {need}\n"
        f"CRM contact: {contact_id} · score source: {accepted['source']}{review}"
    )


def public_lead(lead: dict) -> dict[str, Any]:
    """Fields the API echoes back. Drops anything the caller stuffed in besides the known form."""
    budget = lead.get("budget_usd")
    return {
        "name": str(lead.get("name") or "").strip(),
        "email": str(lead.get("email") or "").strip().lower(),
        "company": str(lead.get("company") or "").strip(),
        "role": str(lead.get("role") or "").strip(),
        "budget_usd": budget if budget is not None else "",
        "timeline": str(lead.get("timeline") or "").strip(),
        "need": str(lead.get("need") or "").strip(),
        "source": str(lead.get("source") or "").strip(),
        "employees": lead.get("employees") if lead.get("employees") not in ("", None) else "",
    }
