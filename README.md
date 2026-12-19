# AI Lead Qualifier and CRM Router

Version 1.0.0 · Jhaycee Anthony P. Acain

A self-hosted n8n workflow that takes a lead from a webhook, scores it, and routes it. Hot and warm leads are upserted in HubSpot and posted to Slack. Cold leads are stored and do not ping a channel. The score is a documented rubric plus a local model (`qwen2.5:3b`). The model can change the score only when it stays within 15 points of the rubric.

Software cost is **$0**. HubSpot Free CRM and a Slack incoming webhook are optional. With both left blank, the same payloads are stored on this machine and the tests still run.

![Workflow](docs/diagrams/n8n-lead-qualifier-workflow.svg)

Demo: [`demo/demo.mp4`](demo/demo.mp4) and [`demo/demo.gif`](demo/demo.gif).

Formal notes: [`docs/AI-Lead-Qualifier.pdf`](docs/AI-Lead-Qualifier.pdf). Deck: [`docs/AI-Lead-Qualifier-Deck.pptx`](docs/AI-Lead-Qualifier-Deck.pptx) and [`docs/AI-Lead-Qualifier-Deck.pdf`](docs/AI-Lead-Qualifier-Deck.pdf).

## Results (measured on this PC, 15 December 2026)

| Check | Result |
|---|---|
| Unit tests inside the container | **18/18** |
| HTTP rubric suite | **25/25** (18 labeled leads, one duplicate, invalid, oversized) |
| n8n webhook through Caddy (`https://localhost:8443/webhook/lead-qualify`) | **5/5** |
| Security scan of the repo | **9/9** |
| Rubric routing latency | mean **113.24 ms**, p95 **198.04 ms**, max **199.27 ms** (18 leads) |
| Local LLM, 6 leads, `qwen2.5:3b` | **6/6** valid JSON, **6/6** within 15 points, **6/6** same tier, **0** sent to review |
| LLM time | first call **66.5 s** (model load), next five mean **10.1 s**, max of those five **18.9 s** |
| n8n hot lead | HTTP 200 in **639 ms**, score 100, HubSpot `created`, Slack posted |
| n8n duplicate of that lead | HubSpot `updated` (same contact) |
| n8n cold lead | score 0, Slack **not** posted |

Tier mix of the 18 labeled leads: **5 hot, 7 warm, 6 cold**. The duplicate hot lead makes the audit log 6 hot / 7 warm / 6 cold (19 qualified rows). Slack posted 13 times and skipped 6.

### What those numbers mean

The rubric is the part you can regression-test. Every labeled lead, including the boundaries at 75, 74, 45, and 44, matched the published score. A second post of the same email updated `mock-1` instead of creating another contact. An invalid email returned HTTP 422 from the demo route and stayed HTTP 200 with `status: invalid` on `/api/qualify`, which is what the n8n switch reads. A 21 KB need was rejected (HTTP 413).

The LLM run is a **confirmation** test, not an independent accuracy study. The prompt tells the model the rubric score and asks it to stay inside the evidence. On this set it returned that score exactly, including the spam cap at 39 and the student lead at 0. That is the behavior the guard is there for: a $90,000 "CEO" offering casino guest posts did not become a hot lead. The separate unit test is the one that proves the guard itself: a model score of 100 against a rubric score of 10 is ignored and the lead stays cold, with `review_required` set.

Routing through n8n added a few hundred milliseconds on top of the rubric. The hot lead was the slowest of the five webhook calls at 639 ms, still well under a second, because that call did not wait on the model (`score_mode: rubric`).

## How it works

```text
Form or webhook
    -> n8n Webhook: New Lead
    -> POST lead-app /api/qualify     (rubric, then Ollama unless score_mode=rubric)
    -> Switch on tier
         hot  -> HubSpot lifecycle opportunity + Slack alert
         warm -> HubSpot lifecycle lead       + Slack note
         cold -> HubSpot lifecycle subscriber + no Slack
         invalid -> HTTP 422, nothing is written to the CRM
```

HubSpot and Slack nodes call the app, which calls the real APIs when `HUBSPOT_TOKEN` and `SLACK_WEBHOOK_URL` are set. Otherwise it records the same property payload locally (`destination: mock`). The workflow file contains no tokens.

### Rubric (max 100)

| Factor | Max | Rule of thumb |
|---|---|---|
| Authority | 25 | Owner, founder, VP, director, and similar titles. Manager or consultant: 15. Engineer: 8. Student or intern: 2, then **−15**. |
| Budget | 25 | ≥ $25,000 → 25; ≥ $8,000 → 18; ≥ $2,000 → 12; any smaller positive amount → 6; "no budget" → 0; blank → 5. |
| Timeline | 20 | This month / ASAP → 20; this quarter → 14; this year → 8; someday → 3; blank → 6. |
| Need | 20 | Two product words (n8n, HubSpot, CRM, Slack, automation, …) → 20; one → 14; vague "software tool" → 8; blank → 4. Homework, backlinks, guest posts, casino copy → 0 and a **−30**, then the score is **capped at 39**. |
| Company | 10 | Named company → 10; work email and no company name → 7; free email and no company → 2. A disposable domain (mailinator and the like) scores 0, **−25**, and cannot be hot (cap 74). |

Hot is **75+**. Warm is **45–74**. Cold is **44 or below**.

## Practical use

Put the webhook behind a "request a demo" form. A founder with a budget and a this-month timeline (Maria, score 100) wakes the sales channel and lands in HubSpot as an opportunity. A manager on Gmail with a $5,000 budget (Jon, score 63) is still saved and posted, with a quieter label. A student homework note (Alex, score 0) is filed as unqualified and does not ping Slack. The same email posted twice updates the contact, which is what you want when someone edits the form and submits again.

The n8n editor path is `https://localhost:8443` (Project 1). The demo form is `http://localhost:8096` and calls the same API the workflow calls. It sends `score_mode: rubric` so a click does not wait on the model.

## Prerequisites (install these first)

| Item | Used here | Why |
|---|---|---|
| Windows 11 64-bit | this PC | Docker Desktop's WSL2 backend |
| Docker Desktop, engine running | Engine with Compose v2 | Builds `lead-app` and runs Ollama |
| Project 1 self-hosted n8n | n8n **3.5.8**, Postgres 16, Caddy, `https://localhost:8443` | Hosts the webhook |
| PowerShell 5.1 or 7 | Windows PowerShell | `scripts\windows\*.ps1` |
| Disk space | Ollama image **8.56 GB**, model volume **1.8 GB**, app image **207 MB** | First `start.ps1` pulls these |
| Optional | HubSpot free account + private app token; Slack free workspace + incoming webhook | Live CRM and chat. Not required to verify. |
| Not required | OpenAI or any paid LLM key, paid n8n, paid HubSpot, paid Slack | |

Python on the host is not required to run or verify the stack. The unit tests run inside the container. `py -3` is only needed if you want to re-run `scripts\benchmark_llm.py` from Windows.

## Start it on Windows 11

From this folder, with Docker Desktop already running and the Project 1 stack up. Command Prompt: `startLeadQualifier.cmd` starts the stack and `stopLeadQualifier.cmd` stops it. The database and the model stay. PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\setup.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\start.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\verify.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\connect-n8n.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\import-workflow.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\test-n8n-webhook.ps1
```

`setup.ps1` copies `.env.example` to `.env` once. It does not overwrite an existing `.env`.

`start.ps1` waits until `lead-app` is healthy. The model download is the container `lead-ollama-init`. Watch it with `docker compose logs -f lead-ollama-init` until it exits 0. Rubric mode works before that finishes. Hybrid mode falls back to the rubric if the model is not ready, and sets `review_required` only when the model returns something unusable (`score_mode: llm`). In the default hybrid mode a down model is a normal fallback (`llm.status: error`) and the rubric routes.

Open the form: `http://localhost:8096`

Stop, keep data: `.\scripts\windows\stop.ps1`
Remove containers: `.\scripts\windows\stop.ps1 -Down`
Delete the database and the model: `.\scripts\windows\stop.ps1 -Purge`

### Call the webhook yourself

```powershell
curl.exe -k -X POST https://localhost:8443/webhook/lead-qualify -H "Content-Type: application/json" -d "{\"name\":\"Maria Santos\",\"email\":\"maria.santos@northwind.io\",\"company\":\"Northwind Logistics\",\"role\":\"VP Operations\",\"budget_usd\":40000,\"timeline\":\"this month\",\"need\":\"We need n8n workflows to route inbound leads into HubSpot and Slack.\",\"score_mode\":\"rubric\"}"
```

## Turn on real HubSpot and Slack

1. HubSpot free CRM → Settings → Integrations → Private Apps → create a token that can read and write contacts (and notes, if you want the qualification note). Put it in `.env` as `HUBSPOT_TOKEN`.
2. Slack → your free workspace → an incoming webhook. Put the `https://hooks.slack.com/services/...` URL in `SLACK_WEBHOOK_URL`. Any other host is rejected.
3. `docker compose up -d` so the app reloads `.env`.
4. Send one labeled hot lead **without** resetting first if you want to see a real contact. The local tests use fictional addresses such as `northwind.io` and `northstar.example`. Use a real mailbox domain for a live portal; some portals reject `.example`.

## Hardware and cost

| | Minimum | Recommended | Measured on this run |
|---|---|---|---|
| RAM | 8 GB, Docker given ~6 GB | 16 GB | `lead-ollama` **2.80 GiB** / 6 GiB with the model loaded; `lead-app` **54 MiB** / 256 MiB; n8n **455 MiB**; Postgres **59 MiB**; Caddy **52 MiB** |
| CPU | 4 cores | 8 threads | Rubric route ~0.11 s; LLM ~10 s after the model is loaded |
| Disk | 15 GB free | 25 GB free | Image `ollama/ollama` **8.56 GB** + model volume **1.8 GB** + app image **207 MB** |
| GPU | none | optional, not required | This run was CPU only |
| Monthly software | **$0** | **$0** | HubSpot Free, Slack free webhook, self-hosted n8n, Ollama. Electricity only. |

## Pros

- The path recruiters ask for (webhook, score, CRM, Slack) is one importable n8n workflow.
- The routing rules are written down and locked to 18 labeled leads, so a later edit that changes a score fails the test.
- The model cannot jump a lead by more than 15 points. Spam language is capped at 39 before the model is asked.
- Repeating an email updates one contact.
- Cold leads do not spam the sales channel.
- It runs on the Project 1 stack you already have, on Windows 11, with no paid API.

## Cons and limitations

- The keyword lists are English. A lead written in another language falls through to the weak or empty need score unless the model, within 15 points, disagrees.
- The LLM benchmark was told the rubric score. Treat 6/6 agreement as "the model did not fight the rubric," not as a blind accuracy rate.
- First hybrid call was 66.5 s while the 1.9 GB model loaded into memory. Budget a warm-up if you demo hybrid mode.
- Live HubSpot and Slack were not called in this run, because no token was configured. The verified path is the local sink plus the payload builder. A live portal can still reject a property value; that error comes back as `hubspot.ok: false` and does not include the token.
- There is no review-queue screen. `review_required: true` is only a field on the response.
- One Ollama container serves one request at a time (`OLLAMA_NUM_PARALLEL=1`).
- Disposable-email and spam lists are short on purpose. A novel throwaway domain is not on the list.
- Slack's free plan keeps a limited message history. The CRM copy is the record that lasts.
- The Ollama image is large (8.56 GB). That is the cost of a local model.

## Security

See [SECURITY.md](SECURITY.md). Short version: bind stays on `127.0.0.1`, `.env` is gitignored, the workflow JSON has no secrets, Slack URLs must be `hooks.slack.com`, and HubSpot is only called at `api.hubapi.com`.

## Troubleshooting

See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

## Version

1.0.0 — see [CHANGELOG.md](CHANGELOG.md).

## Potential and next steps

This is the workflow agencies post most often because the gap it closes is "a form sat in a spreadsheet until someone noticed." The useful next pieces, still on the free tier, are:

1. A hot-lead branch that includes a booking link in the Slack text.
2. A small review list in the demo UI for `review_required` rows, so a person can override the tier.
3. Round-robin owner assignment once you have more than one HubSpot user (the free CRM allows this; the owner id would be a setting, not a hard-coded name).
4. A second language list, or a hybrid prompt that does not reveal the rubric score, if you want a real disagreement rate instead of a confirmation rate.
5. Phone-number dedupe beside email.

Not next: a paid enrichment API. It would break the $0 claim for a gain this rubric does not need on a short form.
