#!/usr/bin/env node
const { spawnSync } = require("node:child_process");
const { join } = require("node:path");

const args = process.argv.slice(2);
if (!args.length || args[0] === "--project") args.unshift("install");

const candidates = process.platform === "win32"
  ? [["py", "-3"], ["python"], ["python3"]]
  : [["python3"], ["python"]];
const installer = join(__dirname, "..", "install.py");

for (const [python, ...flags] of candidates) {
  const probe = spawnSync(python, [
    ...flags, "-I", "-c", "import sys; sys.exit(sys.version_info < (3, 11))"
  ], { stdio: "ignore" });
  if (probe.status !== 0) continue;

  const run = spawnSync(python, [...flags, installer, ...args], { stdio: "inherit" });
  if (run.error) console.error(run.error.message);
  process.exitCode = run.status ?? 1;
  return;
}
console.error("RStack needs Python 3.11 or newer. Install it from https://www.python.org/downloads/ and reopen your terminal.");
process.exitCode = 1;
