"""SQLite audit log for scores, CRM upserts, and Slack notifications."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS qualifications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  email TEXT,
  lead_json TEXT NOT NULL,
  rubric_score INTEGER,
  accepted_score INTEGER,
  tier TEXT,
  source TEXT,
  review_required INTEGER NOT NULL DEFAULT 0,
  ok INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS contacts (
  email TEXT PRIMARY KEY,
  contact_id TEXT NOT NULL,
  destination TEXT NOT NULL,
  action TEXT NOT NULL,
  properties_json TEXT NOT NULL,
  note TEXT,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notifications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  email TEXT,
  tier TEXT,
  destination TEXT NOT NULL,
  posted INTEGER NOT NULL,
  body TEXT
);
CREATE TABLE IF NOT EXISTS meta (
  k TEXT PRIMARY KEY,
  v INTEGER NOT NULL
);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class Store:
    def __init__(self, path: str):
        self.path = path
        self.lock = threading.Lock()
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with self._conn() as conn:
            conn.executescript(SCHEMA)

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=15)
        conn.row_factory = sqlite3.Row
        return conn

    def reset(self) -> None:
        with self.lock, self._conn() as conn:
            conn.execute("DELETE FROM qualifications")
            conn.execute("DELETE FROM contacts")
            conn.execute("DELETE FROM notifications")
            conn.execute("DELETE FROM meta")

    def add_qualification(self, email: str, lead: dict, result: dict, accepted: dict | None) -> int:
        with self.lock, self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO qualifications
                   (created_at, email, lead_json, rubric_score, accepted_score, tier, source, review_required, ok)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    utc_now(),
                    email,
                    json.dumps(lead, ensure_ascii=False),
                    None if not result.get("ok") else result.get("score"),
                    None if not accepted else accepted.get("score"),
                    None if not accepted else accepted.get("tier"),
                    None if not accepted else accepted.get("source"),
                    1 if accepted and accepted.get("review_required") else 0,
                    1 if result.get("ok") else 0,
                ),
            )
            return int(cur.lastrowid)

    def get_contact(self, email: str) -> dict | None:
        with self.lock, self._conn() as conn:
            row = conn.execute("SELECT * FROM contacts WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None

    def next_mock_id(self) -> str:
        with self.lock, self._conn() as conn:
            row = conn.execute("SELECT v FROM meta WHERE k = 'mock_seq'").fetchone()
            number = 1 if row is None else int(row["v"]) + 1
            conn.execute(
                "INSERT INTO meta (k, v) VALUES ('mock_seq', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v",
                (number,),
            )
        return f"mock-{number}"

    def save_contact(self, email: str, contact_id: str, destination: str, action: str, properties: dict, note: str) -> None:
        with self.lock, self._conn() as conn:
            conn.execute(
                """INSERT INTO contacts (email, contact_id, destination, action, properties_json, note, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(email) DO UPDATE SET
                     contact_id = excluded.contact_id,
                     destination = excluded.destination,
                     action = excluded.action,
                     properties_json = excluded.properties_json,
                     note = excluded.note,
                     updated_at = excluded.updated_at""",
                (email, contact_id, destination, action, json.dumps(properties, ensure_ascii=False), note, utc_now()),
            )

    def add_notification(self, email: str, tier: str, destination: str, posted: bool, body: str) -> None:
        with self.lock, self._conn() as conn:
            conn.execute(
                """INSERT INTO notifications (created_at, email, tier, destination, posted, body)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (utc_now(), email, tier, destination, 1 if posted else 0, body),
            )

    def stats(self) -> dict:
        with self.lock, self._conn() as conn:
            quals = conn.execute(
                """SELECT tier, COUNT(*) AS n FROM qualifications WHERE ok = 1 GROUP BY tier"""
            ).fetchall()
            contacts = conn.execute(
                """SELECT destination, action, COUNT(*) AS n FROM contacts GROUP BY destination, action"""
            ).fetchall()
            notes = conn.execute(
                """SELECT destination, posted, COUNT(*) AS n FROM notifications GROUP BY destination, posted"""
            ).fetchall()
            invalid = conn.execute("SELECT COUNT(*) AS n FROM qualifications WHERE ok = 0").fetchone()["n"]
            total = conn.execute("SELECT COUNT(*) AS n FROM qualifications WHERE ok = 1").fetchone()["n"]
        by_tier = {"hot": 0, "warm": 0, "cold": 0}
        for row in quals:
            if row["tier"] in by_tier:
                by_tier[row["tier"]] = row["n"]
        created = sum(row["n"] for row in contacts if row["action"] == "created")
        updated = sum(row["n"] for row in contacts if row["action"] == "updated")
        # contacts table stores the latest action only, so created/updated there is "last action".
        # Notification rows are the full history.
        slack_posted = sum(row["n"] for row in notes if row["posted"] == 1 and row["destination"] in ("mock", "slack"))
        slack_skipped = sum(row["n"] for row in notes if row["destination"] == "skipped")
        return {
            "qualified": total,
            "invalid": invalid,
            "by_tier": by_tier,
            "contacts_stored": sum(row["n"] for row in contacts),
            "contacts_last_action_created": created,
            "contacts_last_action_updated": updated,
            "slack_posted": slack_posted,
            "slack_skipped": slack_skipped,
        }

    def recent(self, limit: int = 8) -> list[dict]:
        with self.lock, self._conn() as conn:
            rows = conn.execute(
                """SELECT id, created_at, email, rubric_score, accepted_score, tier, source, review_required, ok
                   FROM qualifications ORDER BY id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
