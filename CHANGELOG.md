# Changelog

All notable changes to the AI Lead Qualifier and CRM Router are recorded here.
The version number matches the `version` field from `GET /api/health`.

## 1.0.0 — 2026-12-15

First public portfolio release.

- Webhook workflow for self-hosted n8n: validate, score, route hot / warm / cold, upsert a HubSpot contact, and notify Slack for hot and warm leads only.
- Deterministic rubric (0–100) with published thresholds: hot at 75 or above, warm at 45 or above, otherwise cold.
- Local Ollama (`qwen2.5:3b`) in hybrid mode. The model score is used only when it lands within 15 points of the rubric. Outside that band the rubric routes the lead and `review_required` is set.
- HubSpot Free CRM and Slack incoming webhooks when tokens are present. The same payloads are stored locally when they are not, so the project runs at $0 without those accounts.
- Windows 11 scripts: setup, start, stop, verify, connect n8n, import the workflow, and test the webhook.
- Command Prompt wrappers `startLeadQualifier.cmd` and `stopLeadQualifier.cmd`. Stopping keeps the database and the model.
- Demo form at `http://localhost:8096`.
- Fictional labeled set of 18 leads used as the regression suite.
- Deck rebuilt at 10 × 5.625 inches, matching the Project 1 slide size. The measured figures are unchanged.

## Unreleased

Nothing yet. See the "Potential and next steps" section of the README.
