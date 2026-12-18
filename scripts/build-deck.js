const { spawnSync } = require("child_process");
const path = require("path");

const script = path.join(__dirname, "..", "docs", "build_deck.py");
const result = spawnSync("py", ["-3", script], { stdio: "inherit" });
process.exit(result.status == null ? 1 : result.status);
