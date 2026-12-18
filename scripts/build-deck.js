const path = require("path");
const PptxGenJS = require("pptxgenjs");

const ROOT = path.join(__dirname, "..");
const OUT = path.join(ROOT, "docs", "AI-Lead-Qualifier-Deck.pptx");
const WF = path.join(ROOT, "docs", "diagrams", "n8n-lead-qualifier-workflow.png");
const ARCH = path.join(ROOT, "docs", "diagrams", "windows11-architecture.png");

const pres = new PptxGenJS();
pres.layout = "LAYOUT_WIDE";
pres.title = "AI Lead Qualifier and CRM Router";
pres.author = "Jhaycee Anthony P. Acain";
pres.subject = "Project 5 — webhook, local score, HubSpot Free, Slack";
pres.company = "Jhaycee Anthony P. Acain";

function slide() {
  const s = pres.addSlide();
  s.background = { color: "FFFFFF" };
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 0.12, h: 7.5, fill: { color: "111111" } });
  return s;
}
function title(s, text) {
  s.addText(text, { x: 0.45, y: 0.28, w: 12.4, h: 0.48, fontFace: "Calibri", fontSize: 28, bold: true, color: "111111", margin: 0, isTextBox: true });
}
function body(s, text, y, h) {
  s.addText(text, { x: 0.45, y: y, w: 12.4, h: h, fontFace: "Calibri", fontSize: 18, color: "222222", margin: 0, isTextBox: true });
}
function footer(s, n) {
  s.addText("AI Lead Qualifier  ·  v1.0.0  ·  Jhaycee Anthony P. Acain", { x: 0.45, y: 7.12, w: 9.5, h: 0.24, fontFace: "Calibri", fontSize: 12, color: "666666", margin: 0, isTextBox: true });
  s.addText(String(n), { x: 12.1, y: 7.12, w: 0.7, h: 0.24, fontFace: "Calibri", fontSize: 12, color: "666666", align: "right", margin: 0, isTextBox: true });
}

{
  const s = slide();
  s.addText("PROJECT 5  ·  VERSION 1.0.0", { x: 0.55, y: 1.7, w: 11, h: 0.32, fontFace: "Calibri", fontSize: 14, color: "555555", margin: 0, isTextBox: true });
  s.addText("AI Lead Qualifier\nand CRM Router", { x: 0.55, y: 2.1, w: 11, h: 1.7, fontFace: "Calibri", fontSize: 44, bold: true, color: "111111", margin: 0, isTextBox: true });
  s.addText("Webhook  →  local score  →  HubSpot Free CRM  +  Slack\nWindows 11  ·  Docker  ·  self-hosted n8n  ·  $0", { x: 0.55, y: 4.1, w: 11, h: 0.8, fontFace: "Calibri", fontSize: 18, color: "333333", margin: 0, isTextBox: true });
  footer(s, 1);
}
{
  const s = slide();
  title(s, "What the workflow does");
  body(s, "A form or any other system posts a lead to n8n. The qualifier scores it from 0 to 100 and assigns hot, warm, or cold. Hot and warm leads are written to HubSpot and posted to Slack. Cold leads are stored and do not ping a channel. The same email updates one contact instead of creating a second one.", 1.0, 1.6);
  const rows = [
    [
      { text: "Step", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
      { text: "What happens", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
    ],
    ["1  Webhook", "POST /webhook/lead-qualify on the self-hosted n8n"],
    ["2  Score", "Rubric always. Local LLM only if it stays within 15 points."],
    ["3  HubSpot", "Hot = opportunity, warm = lead, cold = subscriber"],
    ["4  Slack", "Posted for hot and warm. Skipped for cold and invalid."],
  ];
  s.addTable(rows, { x: 0.45, y: 2.8, w: 12.4, h: 3.6, colW: [3.2, 9.2], fontFace: "Calibri", fontSize: 16, color: "111111", border: [{ pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }], valign: "middle" });
  footer(s, 2);
}
{
  const s = slide();
  title(s, "Where it runs");
  s.addImage({ path: ARCH, x: 0.4, y: 0.95, w: 12.5, h: 5.9 });
  footer(s, 3);
}
{
  const s = slide();
  title(s, "n8n route");
  s.addImage({ path: WF, x: 0.35, y: 0.9, w: 12.6, h: 6.0 });
  footer(s, 4);
}
{
  const s = slide();
  title(s, "The score, in plain rules");
  const rows = [
    [
      { text: "Factor", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
      { text: "Max", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
      { text: "What moves it", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
    ],
    ["Authority", "25", "Owner or VP scores high. Student or intern is 2, then minus 15."],
    ["Budget", "25", "$25k+ is 25. $8k+ is 18. $2k+ is 12. Blank is 5. No budget is 0."],
    ["Timeline", "20", "This month is 20. This quarter is 14. Someday is 3."],
    ["Need", "20", "Two product words are 20. Spam language is 0 and the score caps at 39."],
    ["Company", "10", "A named company is 10. A disposable email cannot be hot."],
  ];
  s.addTable(rows, { x: 0.45, y: 1.05, w: 12.4, h: 4.3, colW: [2.2, 1.2, 9.0], fontFace: "Calibri", fontSize: 15, color: "111111", border: [{ pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }], valign: "middle" });
  body(s, "Hot is 75 or above. Warm is 45 to 74. Cold is 44 or below.", 5.7, 0.5);
  footer(s, 5);
}
{
  const s = slide();
  title(s, "The model cannot invent a hot lead");
  body(s, "Ollama (qwen2.5:3b) runs on this PC. Its score is used only when it is within 15 points of the rubric. A wider gap keeps the rubric score and sets review_required. Spam language is capped at 39 before the model is asked.", 1.05, 1.5);
  const rows = [
    [
      { text: "Case", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
      { text: "Result", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
    ],
    ["Unit test: model says 100, rubric says 10", "Stays cold. Source is the rubric. Review is required."],
    ["Live model, 6 leads including 74, 75, and spam 39", "6/6 valid JSON. 6/6 within 15 points. 0 sent to review."],
    ["$90k CEO offering casino guest posts", "Score 39, cold. Slack is not posted."],
  ];
  s.addTable(rows, { x: 0.45, y: 2.8, w: 12.4, h: 3.2, colW: [6.2, 6.2], fontFace: "Calibri", fontSize: 15, color: "111111", border: [{ pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }], valign: "middle" });
  footer(s, 6);
}
{
  const s = slide();
  title(s, "Measured results");
  const rows = [
    [
      { text: "Check", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
      { text: "Result", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
    ],
    ["Unit tests in the container", "18/18"],
    ["HTTP rubric suite", "25/25"],
    ["n8n webhook via Caddy", "5/5"],
    ["Security scan", "9/9"],
    ["Rubric route, 18 leads", "Mean 113 ms, p95 198 ms"],
    ["n8n hot lead", "639 ms, score 100, Slack posted, contact created"],
    ["Same email again", "Contact updated, not duplicated"],
    ["n8n cold lead", "Score 0, Slack not posted"],
  ];
  s.addTable(rows, { x: 0.45, y: 1.0, w: 12.4, h: 5.6, colW: [5.4, 7.0], fontFace: "Calibri", fontSize: 16, color: "111111", border: [{ pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }], valign: "middle" });
  footer(s, 7);
}
{
  const s = slide();
  title(s, "How to read the numbers");
  body(s, "The 18 labeled leads are the regression test. Boundaries at 75, 74, 45, and 44 matched the written rules. That is the number you can hold the code to.\n\nThe six LLM calls are a confirmation, not a blind accuracy study. The prompt includes the rubric score. The model returned that score exactly, including the spam cap. The separate unit test is what proves a wild model score cannot promote a cold lead.\n\nThe first LLM call took 66.5 seconds while the 1.9 GB model loaded. The next five averaged 10.1 seconds. Rubric routing, which the demo and the webhook test use, stays under 0.2 seconds before n8n and under 0.7 seconds through n8n.", 1.05, 5.4);
  footer(s, 8);
}
{
  const s = slide();
  title(s, "Practical use");
  body(s, "Point a “request a demo” form at the webhook.\n\nMaria, VP at Northwind, budget $40,000, this month, wants n8n into HubSpot and Slack. Score 100. Slack fires. HubSpot lifecycle is opportunity.\n\nJon, marketing manager on Gmail, budget $5,000, this quarter. Score 63. Saved and posted, with a warm label.\n\nAlex, a student asking for homework help. Score 0. Filed as unqualified. The sales channel stays quiet.\n\nIf Maria submits the form again, the same contact is updated.", 1.05, 5.2);
  footer(s, 9);
}
{
  const s = slide();
  title(s, "Pros, cons, limits");
  s.addText("Pros", { x: 0.45, y: 1.0, w: 6, h: 0.35, fontFace: "Calibri", fontSize: 18, bold: true, color: "111111", margin: 0, isTextBox: true });
  s.addText([
    { text: "One importable n8n workflow for the request people actually post.", options: { bullet: true, breakLine: true } },
    { text: "Rules are written down and locked to 18 leads.", options: { bullet: true, breakLine: true } },
    { text: "A bad model score cannot jump more than 15 points.", options: { bullet: true, breakLine: true } },
    { text: "Runs on the Project 1 stack. Software cost is $0.", options: { bullet: true } },
  ], { x: 0.45, y: 1.45, w: 6.1, h: 3.2, fontFace: "Calibri", fontSize: 16, color: "222222", paraSpaceAfter: 10, isTextBox: true });
  s.addText("Limits", { x: 6.9, y: 1.0, w: 6, h: 0.35, fontFace: "Calibri", fontSize: 18, bold: true, color: "111111", margin: 0, isTextBox: true });
  s.addText([
    { text: "Keyword lists are English.", options: { bullet: true, breakLine: true } },
    { text: "LLM agreement was measured with the rubric score in the prompt.", options: { bullet: true, breakLine: true } },
    { text: "Live HubSpot and Slack were not called; no token was set. The sink and the payload were verified.", options: { bullet: true, breakLine: true } },
    { text: "There is a review flag, not a review screen.", options: { bullet: true } },
  ], { x: 6.9, y: 1.45, w: 5.9, h: 4.2, fontFace: "Calibri", fontSize: 16, color: "222222", paraSpaceAfter: 10, isTextBox: true });
  footer(s, 10);
}
{
  const s = slide();
  title(s, "Hardware and cost");
  const rows = [
    [
      { text: "", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
      { text: "Minimum", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
      { text: "This run", options: { fill: { color: "111111" }, color: "FFFFFF", bold: true } },
    ],
    ["RAM", "8 GB", "Ollama 2.80 GiB with the model loaded. App 54 MiB. n8n 455 MiB."],
    ["Disk", "15 GB free", "Ollama image 8.56 GB + model 1.8 GB + app 207 MB"],
    ["CPU", "4 cores", "Rubric ~0.11 s. LLM ~10 s after load. No GPU."],
    ["Software / month", "$0", "HubSpot Free, Slack webhook, self-hosted n8n, Ollama"],
  ];
  s.addTable(rows, { x: 0.45, y: 1.15, w: 12.4, h: 4.2, colW: [2.6, 2.4, 7.4], fontFace: "Calibri", fontSize: 15, color: "111111", border: [{ pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }], valign: "middle" });
  body(s, "Electricity is the only operating cost. A paid enrichment API is intentionally not part of this project.", 5.7, 0.8);
  footer(s, 11);
}
{
  const s = slide();
  title(s, "Start it on Windows 11");
  body(s, "Docker Desktop running. Project 1 n8n already up at https://localhost:8443.", 1.0, 0.4);
  s.addText("setup.ps1     copies .env.example once\nstart.ps1      builds and waits until the app is healthy\nverify.ps1     18 unit tests and the 25-check HTTP suite\nconnect-n8n.ps1    lets n8n reach lead-app\nimport-workflow.ps1    imports and publishes the workflow\ntest-n8n-webhook.ps1    hot, warm, cold, invalid, duplicate", { x: 0.45, y: 1.6, w: 12.3, h: 3.3, fontFace: "Consolas", fontSize: 16, color: "111111", margin: 0, isTextBox: true });
  body(s, "Form: http://localhost:8096     Webhook: https://localhost:8443/webhook/lead-qualify\nLeave HubSpot and Slack blank to stay local. Paste a free-account token when you want the live services.", 5.2, 1.1);
  footer(s, 12);
}
{
  const s = slide();
  title(s, "Secrets");
  const rows = [
    ["Bind", "127.0.0.1 only"],
    [".env", "Gitignored. The workflow file has no token."],
    ["Slack URL", "Rejected unless the host is hooks.slack.com"],
    ["HubSpot", "Called only at api.hubapi.com"],
    ["Reset", "Turn ALLOW_RESET off before any non-local deploy"],
  ];
  s.addTable(rows, { x: 0.45, y: 1.15, w: 12.4, h: 4.4, colW: [2.6, 9.8], fontFace: "Calibri", fontSize: 18, color: "111111", border: [{ pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }, { pt: 0.5, color: "111111" }], valign: "middle" });
  footer(s, 13);
}
{
  const s = slide();
  title(s, "What to build next");
  s.addText([
    { text: "A booking link in the hot Slack message.", options: { bullet: true, breakLine: true } },
    { text: "A short review list for rows flagged review_required.", options: { bullet: true, breakLine: true } },
    { text: "Round-robin HubSpot owner once there is more than one user.", options: { bullet: true, breakLine: true } },
    { text: "A hybrid prompt that does not reveal the rubric score, if you want a real disagreement rate.", options: { bullet: true, breakLine: true } },
    { text: "Phone-number dedupe beside email.", options: { bullet: true } },
  ], { x: 0.5, y: 1.15, w: 12.2, h: 4.2, fontFace: "Calibri", fontSize: 20, color: "222222", paraSpaceAfter: 14, isTextBox: true });
  body(s, "Keep the next step on the free tier. A paid data API would drop the $0 claim for a short form that does not need it.", 5.6, 0.9);
  footer(s, 14);
}

pres.writeFile({ fileName: OUT }).then(() => console.log(OUT)).catch((err) => { console.error(err); process.exit(1); });
