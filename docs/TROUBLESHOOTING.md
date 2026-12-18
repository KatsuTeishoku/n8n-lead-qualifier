# Troubleshooting and FAQ

Windows 11 + Docker Desktop + the Project 1 self-hosted n8n stack. Times below are Asia/Manila (UTC+8) when a log line includes a clock time.

## Windows startup

**`docker` is not recognized.** Install Docker Desktop, start it, and wait until it says the engine is running. Then open a new PowerShell window.

**`start.ps1` says a positional parameter cannot be found.** Run it as a file, not by pasting `docker compose` into the script by accident:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\start.ps1
```

The scripts call `docker.exe` so PowerShell does not treat `-d` and `--build` as its own switches.

**Port 8096 or 11436 is already in use.** Change `APP_PORT` or `OLLAMA_PORT` in `.env`, then `docker compose up -d`.

**`lead-app` stays unhealthy.** `docker compose logs lead-app`. The usual cause is the image still building, or `lead-ollama` not healthy yet. The app waits for the Ollama daemon, not for the model download.

**The first hybrid score is slow or falls back to the rubric.** The model download is a separate container:

```powershell
docker compose logs -f lead-ollama-init
```

Wait until that container exits 0. `docker exec lead-ollama ollama list` should show `qwen2.5:3b`. Until then, hybrid mode records `llm.status = error` and routes on the rubric.

**WSL needs more memory.** Docker Desktop → Settings → Resources. Give WSL at least 8 GB if Ollama is running next to n8n. 16 GB is the comfortable size for this project plus the Project 1 stack.

## n8n

**Webhook returns 404.** The workflow is imported but not published, or n8n has not registered the path yet. Re-run `scripts\windows\import-workflow.ps1` and wait a few seconds. The test script retries a 404 five times.

**Webhook hangs, then 500 / empty.** n8n cannot reach `http://lead-app:8096`. Re-run `scripts\windows\connect-n8n.ps1`. Joining the network is lost if you recreate the n8n container; run the script again. On Docker Desktop you can also change the HTTP node URLs to `http://host.docker.internal:8096/...`.

**`publish:workflow` is not a command.** Your n8n is older than the Project 1 image this repo was verified with (n8n 3.5.x). Upgrade the Project 1 image, or publish the workflow from the editor at `https://localhost:8443`.

**The switch sends every lead down one output.** Open the execution in n8n. The Qualify node must return JSON with `status` and `accepted.tier`. A non-JSON body means the app was down or the URL is wrong.

## HubSpot free CRM

**Contacts are `mock-1` instead of real HubSpot ids.** `HUBSPOT_TOKEN` is empty. Create a free HubSpot account, a private app, and paste the token into `.env`. Then `docker compose up -d`.

**HubSpot returns 400 on a property.** The payload uses standard properties only: `email`, `firstname`, `lastname`, `company`, `jobtitle`, `lifecyclestage`, `hs_lead_status`. A portal that has customized those options can reject a value. The contact error is returned to the webhook as `hubspot.ok = false` and the token is not included in the message.

**The note does not appear.** Notes use HubSpot association type 202 (note → contact). `hubspot.note_error` is set when the contact was saved and the note was not. The contact itself is kept.

## Slack

**No Slack message, and the response says `destination: mock`.** `SLACK_WEBHOOK_URL` is empty. Create an incoming webhook in a free Slack workspace and paste the URL.

**The app rejects the webhook URL.** The host must be exactly `hooks.slack.com` and the scheme must be `https`.

**Cold leads never reach Slack.** That is the router. Cold leads are still written to the CRM (or the local mock) with lifecycle `subscriber` and status `UNQUALIFIED`.

## Scores

**A lead I consider hot came out warm.** Read `reasons` and `rubric.factors`. The usual causes are a free email with no company name, a missing budget, or a student/intern role (minus 15). Spam phrases cap the score at 39.

**The LLM tier and the rubric tier differ.** If the gap is more than `LLM_TOLERANCE` (default 15), the rubric wins and `review_required` is true. That is the guard against a model inventing a hot lead.

**I want the same number every time.** Send `"score_mode": "rubric"` in the JSON body. The demo form does this. The n8n workflow passes the body through, so the same field works on the webhook.

## FAQ

**Does this need a paid n8n, OpenAI, HubSpot, or Slack plan?** No. n8n is the self-hosted image from Project 1. The score model is local. HubSpot Free and a Slack incoming webhook are $0. With the tokens left blank, the project still runs and records what it would have sent.

**Where is the database?** Docker volume `lead-qualifier_lead_data`, file `/data/leads.db` inside `lead-app`. `.\scripts\windows\stop.ps1 -Purge` deletes it.

**Can I point a real website form at this?** Only after you set `LEAD_API_KEY`, set `ALLOW_RESET=0`, and put a real TLS reverse proxy in front. The published ports are for localhost.

**Why is the demo form not calling the n8n webhook?** The form calls the same API the workflow calls, on port 8096, so the recording does not depend on the self-signed certificate. The webhook test is `scripts\windows\test-n8n-webhook.ps1`.
