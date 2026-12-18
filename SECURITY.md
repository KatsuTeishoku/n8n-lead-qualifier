# Security and secrets checklist

Version 1.0.0. Author: Jhaycee Anthony P. Acain.

This project handles lead records (name, email, company, budget, and a free-text need). Treat that as personal data. The default bind is `127.0.0.1` and the default HubSpot and Slack settings are empty, so a fresh clone does not send leads anywhere except the local audit database.

## Checklist before you use it

| Check | What good looks like |
|---|---|
| Bind address | `BIND_ADDR=127.0.0.1` in `.env`. Do not publish 8096 or 11436 on a public interface. |
| Secrets file | `.env` exists only on the machine. It is listed in `.gitignore`. Never commit it. |
| HubSpot token | A HubSpot **private app** token (`pat-...`), scoped to `crm.objects.contacts.read` and `crm.objects.contacts.write` plus notes if you want the qualification note. Stored only in `.env` as `HUBSPOT_TOKEN`. |
| Slack webhook | `https://hooks.slack.com/services/...` only. The app rejects any other host so a pasted URL cannot be aimed at an internal address. |
| API key | Set `LEAD_API_KEY` and send `X-API-Key` if anything other than your own browser on this PC can reach port 8096. The n8n workflow forwards the caller's header. |
| Reset switch | `ALLOW_RESET=1` lets `POST /api/reset` wipe the local audit log. Set it to `0` if the port is reachable beyond localhost. |
| n8n | Use the Project 1 stack (Caddy TLS, Postgres not published, `N8N_BLOCK_ENV_ACCESS_IN_NODE=true`). The workflow file contains no tokens. |
| Ollama | The model stays on this PC. Lead text is sent to the local Ollama container, not to a paid API, when `QUALIFY_MODE=hybrid`. |
| Image hardening | `lead-app` drops all capabilities, sets `no-new-privileges`, and runs as uid 10001. The named volume is created from that same user, so SQLite does not need `CHOWN`. The process cannot bind privileged ports or add capabilities back. |
| Logs | The app does not log the lead email, the HubSpot token, or the Slack URL. |
| Demo data | The labeled samples are fictional. Do not load a real export into the demo form on a shared machine. |

## What the workflow file is allowed to contain

`workflows/lead-qualifier-n8n-workflow.json` may contain the internal URL `http://lead-app:8096`. It must not contain `hooks.slack.com/services/` or a `pat-` token. `tests/test_workflow.py` checks that.

## If a token leaks

1. In HubSpot, rotate or delete the private app token.
2. In Slack, regenerate the incoming webhook (the old URL stops working).
3. Replace the values in `.env` and run `docker compose up -d` so the app picks them up.
4. If the token was committed, remove it from git history before any push and rotate it anyway. Deleting the line in a new commit does not remove it from old commits.
