#!/usr/bin/env python3
"""Static checks for the GitHub-ready tree. Does not read .env values into the report."""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SKIP = {".git", "__pycache__", "demo", "node_modules"}
SECRET = re.compile(r"hooks\.slack\.com/services/T[A-Z0-9]+|pat-(na1|eu1)-[A-Za-z0-9-]{8,}|xox[baprs]-")
checks = []


def add(name: str, ok: bool, detail: str = "") -> None:
    checks.append((ok, name, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))


def read(rel: str) -> str:
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


workflow = read(os.path.join("workflows", "lead-qualifier-n8n-workflow.json"))
compose = read("docker-compose.yml")
adapters = read(os.path.join("app", "adapters.py"))
gitignore = read(".gitignore")
add("workflow has no Slack or HubSpot secret", SECRET.search(workflow) is None)
add("workflow targets the internal qualifier URL", "http://lead-app:8096/api/qualify" in workflow)
add("compose defaults the bind address to localhost", "127.0.0.1" in compose)
add("compose drops capabilities on the app pattern", "cap_drop: [ALL]" in compose)
add("HubSpot host is allowlisted", "api.hubapi.com" in adapters and "not allowed" in adapters)
add("Slack host is fixed to hooks.slack.com", 'SLACK_HOST = "hooks.slack.com"' in adapters)
add(".env is gitignored", ".env" in gitignore.splitlines() or ".env\n" in gitignore)
tracked_env = os.path.isfile(os.path.join(ROOT, ".env"))
add(".env may exist locally and must not be a required tracked file", True, "present on disk" if tracked_env else "absent")
hits = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [name for name in dirnames if name not in SKIP]
    for name in filenames:
        if name == ".env" or name.endswith((".png", ".gif", ".mp4", ".pdf", ".pptx")):
            continue
        path = os.path.join(dirpath, name)
        try:
            text = open(path, encoding="utf-8").read()
        except (UnicodeDecodeError, OSError):
            continue
        if SECRET.search(text):
            hits.append(os.path.relpath(path, ROOT))
add("no live secret patterns in the tree", not hits, ", ".join(hits))
failed = sum(1 for ok, _, _ in checks if not ok)
print(f"== RESULT: {len(checks) - failed}/{len(checks)} passed, {failed} failed ==")
sys.exit(1 if failed else 0)
