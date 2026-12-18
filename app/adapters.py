"""HubSpot Free CRM and Slack incoming-webhook adapters.

With no token and no webhook URL the same payload builders write to the local
audit store. That is the path the verification suite runs. Set HUBSPOT_TOKEN
and SLACK_WEBHOOK_URL to send the same payloads to the free hosted services.
"""
from __future__ import annotations

import os
from urllib.parse import urlparse

import routing
import store as store_mod

ALLOWED_HUBSPOT_HOSTS = {"api.hubapi.com", "localhost", "127.0.0.1"}
SLACK_HOST = "hooks.slack.com"


def hubspot_mode() -> str:
    return "live" if os.environ.get("HUBSPOT_TOKEN", "").strip() else "mock"


def slack_mode() -> str:
    return "live" if os.environ.get("SLACK_WEBHOOK_URL", "").strip() else "mock"


def _scrub(text: str) -> str:
    cleaned = text.replace(os.environ.get("HUBSPOT_TOKEN", ""), "[redacted]")
    return cleaned[:240]


def _hubspot_base() -> str:
    base = os.environ.get("HUBSPOT_BASE_URL", "https://api.hubapi.com").strip().rstrip("/")
    host = (urlparse(base).hostname or "").lower()
    if host not in ALLOWED_HUBSPOT_HOSTS:
        raise ValueError(f"HUBSPOT_BASE_URL host is not allowed: {host}")
    return base


def upsert_contact(db: store_mod.Store, lead: dict, accepted: dict, reasons: list[str]) -> dict:
    props = routing.hubspot_properties(lead, accepted)
    note = routing.qualification_note(lead, accepted, reasons)
    email = props["email"]
    token = os.environ.get("HUBSPOT_TOKEN", "").strip()
    if not token:
        existing = db.get_contact(email)
        if existing and existing.get("destination") == "mock":
            contact_id = existing["contact_id"]
            action = "updated"
        else:
            contact_id = db.next_mock_id()
            action = "created"
        db.save_contact(email, contact_id, "mock", action, props, note)
        return {
            "ok": True,
            "destination": "mock",
            "action": action,
            "contact_id": contact_id,
            "email": email,
            "lifecycle": props["lifecyclestage"],
            "lead_status": props["hs_lead_status"],
            "properties": props,
            "note": note,
        }
    try:
        base = _hubspot_base()
        import httpx
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        with httpx.Client(timeout=20.0) as client:
            found = _search_contact(client, base, headers, email)
            if found:
                contact_id = found
                action = "updated"
                response = client.patch(f"{base}/crm/v3/objects/contacts/{contact_id}", headers=headers, json={"properties": props})
            else:
                action = "created"
                response = client.post(f"{base}/crm/v3/objects/contacts", headers=headers, json={"properties": props})
            if response.status_code >= 400:
                return {
                    "ok": False,
                    "destination": "hubspot",
                    "action": "error",
                    "email": email,
                    "error": _scrub(f"HubSpot HTTP {response.status_code}: {response.text}"),
                }
            contact_id = str(response.json().get("id") or found)
            note_error = _create_note(client, base, headers, contact_id, note)
        db.save_contact(email, contact_id, "hubspot", action, props, note)
        result = {
            "ok": True,
            "destination": "hubspot",
            "action": action,
            "contact_id": contact_id,
            "email": email,
            "lifecycle": props["lifecyclestage"],
            "lead_status": props["hs_lead_status"],
            "properties": props,
        }
        if note_error:
            result["note_error"] = note_error
        return result
    except Exception as exc:  # noqa: BLE001 — return a short error to the workflow, never a token
        return {"ok": False, "destination": "hubspot", "action": "error", "email": email, "error": _scrub(str(exc))}


def _search_contact(client: httpx.Client, base: str, headers: dict, email: str) -> str | None:
    response = client.post(
        f"{base}/crm/v3/objects/contacts/search",
        headers=headers,
        json={
            "filterGroups": [{"filters": [{"propertyName": "email", "operator": "EQ", "value": email}]}],
            "properties": ["email"],
            "limit": 1,
        },
    )
    if response.status_code >= 400:
        raise RuntimeError(f"HubSpot search HTTP {response.status_code}: {response.text[:200]}")
    results = response.json().get("results") or []
    if not results:
        return None
    return str(results[0]["id"])


def _create_note(client: httpx.Client, base: str, headers: dict, contact_id: str, note: str) -> str | None:
    """HubSpot-defined association 202 is note -> contact. A note failure does not undo the contact."""
    from datetime import datetime, timezone

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    response = client.post(
        f"{base}/crm/v3/objects/notes",
        headers=headers,
        json={
            "properties": {"hs_timestamp": stamp, "hs_note_body": note},
            "associations": [{
                "to": {"id": contact_id},
                "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 202}],
            }],
        },
    )
    if response.status_code >= 400:
        return _scrub(f"note HTTP {response.status_code}: {response.text}")
    return None


def notify(db: store_mod.Store, lead: dict, accepted: dict, contact_id: str) -> dict:
    tier = accepted["tier"]
    if not routing.should_notify(tier):
        db.add_notification(lead["email"], tier, "skipped", False, "")
        return {"ok": True, "posted": False, "destination": "skipped", "tier": tier, "contact_id": contact_id, "text": ""}
    text = routing.slack_text(lead, accepted, contact_id)
    url = os.environ.get("SLACK_WEBHOOK_URL", "").strip()
    if not url:
        db.add_notification(lead["email"], tier, "mock", True, text)
        return {"ok": True, "posted": True, "destination": "mock", "tier": tier, "contact_id": contact_id, "text": text}
    parsed = urlparse(url)
    if parsed.scheme != "https" or (parsed.hostname or "").lower() != SLACK_HOST:
        return {
            "ok": False,
            "posted": False,
            "destination": "slack",
            "tier": tier,
            "error": "SLACK_WEBHOOK_URL must be an https://hooks.slack.com/services/... URL",
        }
    try:
        import httpx
        response = httpx.post(url, json={"text": text}, timeout=10.0)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "posted": False, "destination": "slack", "tier": tier, "error": _scrub(str(exc))}
    if response.status_code >= 400:
        return {
            "ok": False,
            "posted": False,
            "destination": "slack",
            "tier": tier,
            "error": _scrub(f"Slack HTTP {response.status_code}: {response.text}"),
        }
    db.add_notification(lead["email"], tier, "slack", True, text)
    return {"ok": True, "posted": True, "destination": "slack", "tier": tier, "contact_id": contact_id, "text": text}
