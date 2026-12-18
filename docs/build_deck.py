#!/usr/bin/env python3
"""Project 1 deck theme: 10 x 5.625 in. Numbers come from test-evidence/."""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "AI-Lead-Qualifier-Deck.pptx"
ARCH = ROOT / "docs" / "diagrams" / "windows11-architecture.png"
WF = ROOT / "docs" / "diagrams" / "n8n-lead-qualifier-workflow.png"
EVIDENCE = ROOT / "test-evidence"

WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x11, 0x11, 0x11)
INK2 = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x55, 0x55, 0x55)
SOFT = RGBColor(0x66, 0x66, 0x66)
PANEL = RGBColor(0xF5, 0xF5, 0xF5)
HAIR = RGBColor(0xD4, 0xD4, 0xD4)
TITLE = "Archivo"
BODY = "Inter"
NUM = "Urbanist"
CODE = "Consolas"


def fill_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def shape(slide, kind, x, y, w, h, fill):
    item = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    item.fill.solid()
    item.fill.fore_color.rgb = fill
    item.line.fill.background()
    return item


def write(slide, x, y, w, h, text, font, size, bold=False, color=INK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = Inches(0)
    frame.margin_right = Inches(0)
    frame.margin_top = Inches(0)
    frame.margin_bottom = Inches(0)
    for index, line in enumerate(text.split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(0)
        run = paragraph.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font
    return frame


def add_frame(slide):
    fill_bg(slide, WHITE)
    for x, y, w, h in (
        (0.29, 0.23, 9.43, 0.018),
        (0.29, 0.23, 0.018, 0.72),
        (9.70, 0.23, 0.018, 0.72),
        (0.29, 5.38, 9.43, 0.018),
        (0.29, 4.68, 0.018, 0.72),
        (9.70, 4.68, 0.018, 0.72),
    ):
        shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, INK)
    for x, y in ((0.25, 0.88), (9.68, 0.88), (0.25, 4.67), (9.68, 4.67)):
        shape(slide, MSO_SHAPE.OVAL, x, y, 0.07, 0.07, INK)


def stat(slide, x, y, number, label, width=2.2):
    write(slide, x, y, width, 0.42, number, NUM, 26, True)
    write(slide, x, y + 0.42, width, 0.5, label, BODY, 12, False, MUTED)


def row(slide, y, name, detail):
    shape(slide, MSO_SHAPE.RECTANGLE, 0.5, y, 9.0, 0.62, PANEL)
    shape(slide, MSO_SHAPE.RECTANGLE, 0.5, y, 0.07, 0.62, INK)
    write(slide, 0.75, y + 0.08, 2.5, 0.46, name, TITLE, 15)
    write(slide, 3.3, y + 0.08, 6.0, 0.46, detail, BODY, 14, False, INK2)


def picture(slide, path, x, y, w, h):
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))


def llm_times():
    data = json.loads((EVIDENCE / "llm-benchmark.json").read_text(encoding="utf-8"))
    times = [row["llm_ms"] for row in data["rows"]]
    first = times[0] / 1000
    rest = times[1:]
    return first, sum(rest) / len(rest) / 1000, max(rest) / 1000


def build():
    http = json.loads((EVIDENCE / "verify-http.json").read_text(encoding="utf-8"))
    latency = http["latency_ms"]
    first_s, rest_mean_s, rest_max_s = llm_times()
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(5.625)
    prs.core_properties.author = "Jhaycee Anthony P. Acain"
    prs.core_properties.title = "AI Lead Qualifier and CRM Router"
    prs.core_properties.subject = "Project 5"
    blank = prs.slide_layouts[6]

    def new():
        slide = prs.slides.add_slide(blank)
        add_frame(slide)
        return slide

    slide = new()
    write(slide, 0.55, 0.5, 6, 0.28, "PROJECT 5  ·  VERSION 1.0.0", BODY, 12, True)
    write(slide, 0.55, 0.9, 6.2, 1.35, "AI Lead Qualifier\nand CRM Router", TITLE, 32)
    write(slide, 0.55, 2.4, 6, 0.7, "Webhook, local score, HubSpot, Slack.\nWindows 11  ·  Docker  ·  self-hosted n8n", BODY, 15, False, INK2)
    stat(slide, 0.55, 3.45, "$0", "software cost")
    stat(slide, 2.55, 3.45, "25/25", "HTTP checks")
    stat(slide, 4.7, 3.45, "113 ms", "rubric mean")
    write(slide, 0.55, 4.85, 7, 0.28, "Jhaycee Anthony P. Acain    ·    15 Dec 2026", BODY, 12, False, SOFT)

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.28, "WHAT IT DOES", BODY, 12, True)
    write(slide, 0.5, 0.72, 9, 0.4, "One webhook. Four decisions.", TITLE, 22)
    steps = [
        ("01  Webhook", "POST /webhook/lead-qualify on the Project 1 n8n"),
        ("02  Score", "Rubric always. The model only if it stays within 15 points."),
        ("03  HubSpot", "Hot is opportunity. Warm is lead. Cold is subscriber."),
        ("04  Slack", "Posted for hot and warm. Skipped for cold and invalid."),
    ]
    for index, (name, detail) in enumerate(steps):
        row(slide, 1.3 + index * 0.85, name, detail)

    slide = new()
    write(slide, 0.5, 0.32, 9, 0.26, "WHERE IT RUNS", BODY, 12, True)
    picture(slide, ARCH, 0.45, 0.68, 9.1, 4.45)

    slide = new()
    write(slide, 0.5, 0.32, 9, 0.26, "N8N ROUTE", BODY, 12, True)
    picture(slide, WF, 0.45, 0.68, 9.1, 4.45)

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.26, "THE SCORE", BODY, 12, True)
    write(slide, 0.5, 0.7, 9, 0.36, "Five factors. 100 points.", TITLE, 22)
    factors = [
        ("Authority  25", "Owner or VP scores high. Student or intern is 2, then minus 15."),
        ("Budget  25", "$25k+ is 25. $8k+ is 18. $2k+ is 12. Blank is 5. No budget is 0."),
        ("Timeline  20", "This month is 20. This quarter is 14. Someday is 3."),
        ("Need  20", "Two product words are 20. Spam language is 0 and the score caps at 39."),
        ("Company  10", "A named company is 10. A disposable email cannot be hot."),
    ]
    for index, (name, detail) in enumerate(factors):
        y = 1.2 + index * 0.68
        shape(slide, MSO_SHAPE.RECTANGLE, 0.5, y, 0.07, 0.56, INK)
        write(slide, 0.75, y + 0.02, 2.4, 0.5, name, TITLE, 14)
        write(slide, 3.2, y + 0.04, 6.2, 0.48, detail, BODY, 13, False, INK2)
    write(slide, 0.5, 4.7, 9, 0.32, "Hot is 75 or above. Warm is 45 to 74. Cold is 44 or below.", BODY, 14, True)

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.26, "THE MODEL CANNOT INVENT A HOT LEAD", BODY, 12, True)
    write(slide, 0.5, 0.72, 9, 0.7, "Ollama qwen2.5:3b is used only inside 15 points of the rubric.\nA wider gap keeps the rubric and sets review_required.", BODY, 15, False, INK2)
    stat(slide, 0.5, 1.7, "6/6", "valid JSON")
    stat(slide, 2.7, 1.7, "6/6", "within 15 points")
    stat(slide, 5.1, 1.7, "0", "sent to review")
    write(slide, 0.5, 2.9, 9, 1.8, "Unit test: a model score of 100 against a rubric score of 10 stays cold.\n\nThe $90,000 “CEO” offering casino guest posts scored 39 and stayed cold. Slack was not posted.\n\nSpam language is capped at 39 before the model is asked.", BODY, 15, False, INK2)

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.26, "MEASURED ON THIS PC", BODY, 12, True)
    write(slide, 0.5, 0.7, 9, 0.36, "15 Dec 2026", TITLE, 22)
    pairs = [("18/18", "unit tests"), ("25/25", "HTTP suite"), ("5/5", "n8n webhook"), ("9/9", "secret scan")]
    for index, (number, label) in enumerate(pairs):
        stat(slide, 0.5 + index * 2.3, 1.25, number, label)
    write(
        slide,
        0.5,
        2.45,
        9,
        2.3,
        f"Rubric route, 18 leads: mean {latency['mean']:.2f} ms, p95 {latency['p95']:.2f} ms, max {latency['max']:.2f} ms.\n\n"
        "n8n hot lead: HTTP 200 in 638.5 ms, score 100, HubSpot created, Slack posted.\n"
        "The same email again updated that contact. The cold lead scored 0 and Slack was not posted.\n\n"
        f"Model time: first call {first_s:.1f} s. Next five mean {rest_mean_s:.1f} s, max {rest_max_s:.1f} s.",
        BODY,
        15,
        False,
        INK2,
    )

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.26, "HOW TO READ THE NUMBERS", BODY, 12, True)
    notes = [
        ("01", "The rubric is the regression test", "Boundaries at 75, 74, 45, and 44 matched the written rules."),
        ("02", "The model run is a confirmation", "The prompt included the rubric score. 6/6 agreement means it did not fight the rubric."),
        ("03", "The guard is a separate test", "A wild model score of 100 cannot promote a rubric score of 10."),
    ]
    for index, (num, title, detail) in enumerate(notes):
        y = 0.9 + index * 1.25
        write(slide, 0.5, y, 1.1, 0.4, num, NUM, 22, True)
        write(slide, 1.7, y, 7.5, 0.35, title, TITLE, 16)
        write(slide, 1.7, y + 0.4, 7.5, 0.55, detail, BODY, 14, False, INK2)

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.26, "PRACTICAL USE", BODY, 12, True)
    write(slide, 0.5, 0.72, 9, 0.36, "Point a demo form at the webhook.", TITLE, 22)
    cases = [
        ("Maria  100  hot", "VP, Northwind, $40,000, this month. Slack fires. HubSpot lifecycle is opportunity."),
        ("Jon  63  warm", "Marketing manager, $5,000, this quarter. Saved and posted, with a warm label."),
        ("Alex  0  cold", "A student asking for homework help. Filed. The sales channel stays quiet."),
    ]
    for index, (name, detail) in enumerate(cases):
        y = 1.3 + index * 1.05
        shape(slide, MSO_SHAPE.RECTANGLE, 0.5, y, 9.0, 0.9, PANEL)
        write(slide, 0.7, y + 0.1, 8.6, 0.3, name, TITLE, 16)
        write(slide, 0.7, y + 0.44, 8.6, 0.36, detail, BODY, 14, False, INK2)
    write(slide, 0.5, 4.55, 9, 0.4, "If Maria submits the form again, the same contact is updated.", BODY, 14, True)

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.26, "PROS AND LIMITS", BODY, 12, True)
    shape(slide, MSO_SHAPE.RECTANGLE, 0.5, 0.85, 4.35, 3.9, PANEL)
    shape(slide, MSO_SHAPE.RECTANGLE, 5.15, 0.85, 4.35, 3.9, PANEL)
    write(slide, 0.7, 1.0, 4, 0.3, "Pros", TITLE, 16)
    write(slide, 0.7, 1.45, 3.95, 3.0, "One importable workflow.\n\nRules locked to 18 labeled leads.\n\nA bad model score cannot jump more than 15 points.\n\nRuns on the Project 1 stack. Software cost is $0.", BODY, 14, False, INK2)
    write(slide, 5.35, 1.0, 4, 0.3, "Limits", TITLE, 16)
    write(slide, 5.35, 1.45, 3.95, 3.0, "Keyword lists are English.\n\nLLM agreement was measured with the rubric score in the prompt.\n\nLive HubSpot and Slack were not called. No token was set.\n\nThere is a review flag, not a review screen.", BODY, 14, False, INK2)

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.26, "HARDWARE AND COST", BODY, 12, True)
    costs = [
        ("RAM", "lead-ollama 2.80 GiB with the model loaded. App 54 MiB. n8n 455 MiB."),
        ("Disk", "Ollama image 8.56 GB + model volume 1.8 GB + app image 207 MB."),
        ("CPU", "Rubric about 0.11 s. Model about 10 s after load. This run was CPU only."),
        ("Software", "$0. HubSpot Free, Slack webhook, self-hosted n8n, Ollama."),
    ]
    for index, (name, detail) in enumerate(costs):
        row(slide, 0.9 + index * 0.85, name, detail)
    write(slide, 0.5, 4.45, 9, 0.5, "Electricity is the operating cost. A paid enrichment API is not part of this project.", BODY, 14, False, MUTED)

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.26, "START IT ON WINDOWS 11", BODY, 12, True)
    write(slide, 0.5, 0.72, 9, 0.4, "Docker Desktop running. Project 1 n8n up at https://localhost:8443.", BODY, 15, False, INK2)
    commands = "setup.ps1              copies .env.example once\nstart.ps1               builds and waits until the app is healthy\nverify.ps1              18 unit tests and the 25-check HTTP suite\nconnect-n8n.ps1         lets n8n reach lead-app\nimport-workflow.ps1     imports and publishes the workflow\ntest-n8n-webhook.ps1    hot, warm, cold, invalid, duplicate"
    shape(slide, MSO_SHAPE.RECTANGLE, 0.5, 1.3, 9.0, 2.55, PANEL)
    write(slide, 0.7, 1.45, 8.6, 2.3, commands, CODE, 14)
    write(slide, 0.5, 4.05, 9, 0.85, "Form: http://localhost:8096\nWebhook: https://localhost:8443/webhook/lead-qualify\nLeave HubSpot and Slack blank to stay local.", BODY, 14, False, INK2)

    slide = new()
    write(slide, 0.5, 0.38, 9, 0.26, "SECRETS AND WHAT IS NEXT", BODY, 12, True)
    secrets = [
        ("Bind", "127.0.0.1 only. Postgres has no host port."),
        (".env", "Gitignored. The workflow file has no token."),
        ("Slack", "Rejected unless the host is hooks.slack.com."),
        ("HubSpot", "Called only at api.hubapi.com."),
    ]
    for index, (name, detail) in enumerate(secrets):
        y = 0.8 + index * 0.62
        shape(slide, MSO_SHAPE.RECTANGLE, 0.5, y, 0.07, 0.5, INK)
        write(slide, 0.75, y + 0.08, 1.7, 0.34, name, TITLE, 14)
        write(slide, 2.6, y + 0.08, 6.8, 0.34, detail, BODY, 14, False, INK2)
    write(slide, 0.5, 3.45, 9, 1.4, "Next, still on the free tier: a booking link in the hot Slack message, a short review list, and round-robin once there is more than one HubSpot owner.\n\nTurn ALLOW_RESET off before any non-local deploy.", BODY, 14, False, INK2)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
