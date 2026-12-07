// Checks that the browser fixer in script.js gives the same output as
// tools/bidi_ar_en.py for every demo case. Run: node tests/test_script_parity.mjs
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import path from "node:path";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const source = readFileSync(path.join(root, "script.js"), "utf8");
const start = source.indexOf("// ----- BiDi fixer -----");
const end = source.indexOf("function stripMarks");
if (start < 0 || end < 0) throw new Error("BiDi fixer block not found in script.js");

const header = 'const LRI = "\\u2066"; const PDI = "\\u2069"; const LRM = "\\u200e";\n';
const context = {};
vm.createContext(context);
vm.runInContext(`${header}${source.slice(start, end)}\nfunction stripMarks(t){return t;}\nthis.wrapBidi = wrapBidi;`, context);

const cases = JSON.parse(
  execFileSync(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), ["-c", "import json,sys; sys.path.insert(0,'tools'); from bidi_ar_en import _DEMO, wrap; print(json.dumps([[s, wrap(s), wrap(s, mode='html')] for s, _ in _DEMO]))"], { cwd: root, encoding: "utf8" }),
);

let failures = 0;
for (const [input, isolates, html] of cases) {
  for (const [mode, expected] of [["isolates", isolates], ["html", html]]) {
    const got = context.wrapBidi(input, mode).output;
    const ok = got === expected;
    if (!ok) failures++;
    console.log(`${ok ? "PASS" : "FAIL"} | ${mode.padEnd(8)} | ${input}`);
    if (!ok) console.log(`  expected: ${JSON.stringify(expected)}\n  got     : ${JSON.stringify(got)}`);
  }
}
console.log(failures ? `${failures} failure(s)` : `all ${cases.length * 2} parity checks passed`);
process.exit(failures ? 1 : 0);
