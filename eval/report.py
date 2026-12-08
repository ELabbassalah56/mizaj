#!/usr/bin/env python3
"""report.py: score eval/results.json and write eval/report.html.

Every number here is a measurement made by code. Lower "risk" is better.
Naturalness is a human judgment: put it in eval/notes.json (optional) and
the report shows it in its own column, marked as judgment.

  python eval/report.py            # writes eval/report.html, prints a summary
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from bidi_ar_en import LRI, PDI, LRM, check, _PROTECTED, _RUN, _trim, _worth_wrapping  # noqa: E402

ARABIC = "؀-ۿ"
_ASCII_PUNCT = re.compile(r"[,;?]")
_GLUED_AL = re.compile(r"(?:ال|لل)⁦?[A-Za-z]")  # "الAPI": no ـ before the Latin word
_WORD = re.compile(rf"[A-Za-z]+|[{ARABIC}]+")
_SPAN_LTR = re.compile(r"<span\b[^>]*dir=[\"']?ltr", re.IGNORECASE)


def ascii_punct_in_arabic(text: str) -> int:
    """ASCII , ; ? that close an Arabic clause (Arabic letter before or after)."""
    count = 0
    for m in _ASCII_PUNCT.finditer(text):
        before = text[: m.start()].rstrip(" " + LRI + PDI + LRM)[-1:]
        after = text[m.end():].lstrip(" " + LRI + PDI + LRM)[:1]
        if re.match(rf"[{ARABIC}]", before) or re.match(rf"[{ARABIC}]", after):
            if not (before.isdigit() and after.isdigit()):
                count += 1
    return count


_RISKY_INSIDE = re.compile(r"[0-9٠-٩۰-۹%$/:#+&@_().\-]")


def unprotected_runs(text: str) -> list:
    """English runs with no isolate or dir=ltr span around them.

    A run is "risky" when it holds digits or symbols ($5,000, v2.4.1, 99.9%,
    a URL, user_id) or ASCII , ; ? ! : ( ) comes right after it. These are the
    runs SKILL.md says must be isolated. A plain word like الـAPI is not risky.
    """
    protected = [m.span() for m in _PROTECTED.finditer(text)]
    runs = []
    for m in _RUN.finditer(text):
        if any(a <= m.start() < b for a, b in protected):
            continue
        run = _trim(m.group(0))
        if not run or not _worth_wrapping(run):
            continue
        end = m.start() + m.group(0).index(run) + len(run)
        nxt = text[end:end + 1]
        risky = bool(_RISKY_INSIDE.search(run)) or nxt in ",;?!:()"
        runs.append((run, risky))
    return runs


def score(text: str) -> dict:
    words = _WORD.findall(text)
    latin = sum(1 for w in words if w[0].isascii())
    isolated = text.count(LRI) + len(_SPAN_LTR.findall(text))
    runs = unprotected_runs(text)
    balanced = text.count(LRI) == text.count(PDI)
    m = {
        "isolated": isolated,
        "risky": sum(1 for _, r in runs if r),
        "unprotected": len(runs),
        "ascii_punct": ascii_punct_in_arabic(text),
        "glued_al": len(_GLUED_AL.findall(text)),
        "unbalanced": 0 if balanced else 1,
        "check": len(check(text)),
        "latin_share": round(latin / len(words), 2) if words else 0.0,
        "arabic": bool(re.search(rf"[{ARABIC}]", text)),
    }
    m["risk"] = m["risky"] + m["ascii_punct"] + m["glued_al"] + m["unbalanced"]
    return m


COLS = [
    ("risk", "BiDi risk (sum)", "lower is better"),
    ("risky", "Risky runs not isolated", "runs with digits/symbols, or ASCII punctuation next to them"),
    ("unprotected", "All English runs not isolated", "context only: plain words like API count here"),
    ("isolated", "Runs isolated by the model", "U+2066 or dir=ltr"),
    ("ascii_punct", "ASCII , ; ? in Arabic clause", "should be ، ؛ ؟"),
    ("glued_al", "ال glued to English", "should be الـ"),
    ("unbalanced", "Unbalanced isolates", "LRI count ≠ PDI count"),
    ("check", "--check issues (weak)", "known to miss cases"),
    ("latin_share", "Share of English words", "context only"),
]


def mark(text: str) -> str:
    """HTML-escape and make invisible direction marks visible."""
    out = html.escape(text)
    out = out.replace(LRI, '<b class="m">⟨</b>').replace(PDI, '<b class="m">⟩</b>')
    return out.replace(LRM, '<b class="m">‹LRM›</b>').replace("\n", "<br>")


def chips(m: dict) -> str:
    keys = ["risk", "risky", "isolated", "ascii_punct", "glued_al"]
    names = {"risk": "risk", "risky": "risky not isolated", "isolated": "isolated",
             "ascii_punct": "ASCII punct", "glued_al": "glued ال"}
    parts = []
    for k in keys:
        bad = k != "isolated" and m[k] > 0
        parts.append(f'<span class="chip{" bad" if bad else ""}">{names[k]}: {m[k]}</span>')
    return "".join(parts)


def avg(values: list) -> float:
    return round(sum(values) / len(values), 2) if values else 0.0


def build(results: list, prompts: dict, notes: dict) -> tuple[str, list]:
    models = list(dict.fromkeys(r["model"] for r in results))
    by = {(r["model"], r["condition"], r["prompt_id"]): r for r in results}
    summary_rows, md = [], []
    for model in models:
        for cond in ("before", "after"):
            rs = [r for r in results if r["model"] == model and r["condition"] == cond]
            ok = [r for r in rs if not r.get("error")]
            ms = [score(r["output"]) for r in ok]
            row = {k: avg([m[k] for m in ms]) for k, _, _ in COLS}
            row.update(model=model, cond=cond, n=len(ok), errors=len(rs) - len(ok))
            summary_rows.append(row)
            md.append(row)

    head = "".join(f'<th title="{html.escape(t)}">{html.escape(n)}</th>' for _, n, t in COLS)
    body = ""
    for row in summary_rows:
        label = "Before (no skill)" if row["cond"] == "before" else "After (with skill)"
        cells = "".join(f"<td>{row[k]}</td>" for k, _, _ in COLS)
        body += (f'<tr class="{row["cond"]}"><td>{html.escape(row["model"])}</td><td>{label}</td>'
                 f'<td>{row["n"]}</td><td>{row["errors"]}</td>{cells}</tr>')
    summary = (f'<table class="sum"><thead><tr><th>Model</th><th>Run</th><th>Answers</th>'
               f'<th>Errors</th>{head}</tr></thead><tbody>{body}</tbody></table>')

    sections = ""
    for model in models:
        rows = ""
        for p in prompts["prompts"]:
            cells = ""
            for cond in ("before", "after"):
                r = by.get((model, cond, p["id"]))
                if r is None:
                    cells += '<td class="out muted">not run</td>'
                elif r.get("error"):
                    cells += f'<td class="out err">ERROR: {html.escape(r["error"])}</td>'
                else:
                    cells += (f'<td class="out"><div dir="rtl" lang="ar">{mark(r["output"])}</div>'
                              f'<div class="chips">{chips(score(r["output"]))}</div></td>')
            note = notes.get(model, {}).get(p["id"], "")
            rows += (f'<tr><td class="pid">{p["id"]}<br><small>{html.escape(p["topic"])}'
                     f'<br>{html.escape(p["variety"])}</small></td>'
                     f'<td class="prompt" dir="rtl" lang="ar">{mark(p["text"])}</td>{cells}'
                     f'<td class="note">{html.escape(note)}</td></tr>')
        sections += (f'<h2>{html.escape(model)}</h2><table class="side"><thead><tr><th>ID</th>'
                     f'<th>Prompt</th><th>Before (no skill)</th><th>After (with skill)</th>'
                     f'<th>Naturalness note (judgment)</th></tr></thead><tbody>{rows}</tbody></table>')

    page = TEMPLATE.replace("{{SUMMARY}}", summary).replace("{{SECTIONS}}", sections)
    return page, md


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mizaj eval: before vs after the skill</title>
<style>
body{font-family:system-ui,"Segoe UI",Tahoma,sans-serif;margin:24px;color:#1b1f1d;background:#fafaf7;line-height:1.5}
h1{margin:0 0 4px}h2{margin-top:36px;border-bottom:2px solid #1f5c46;padding-bottom:4px}
p.lead{color:#555;max-width:900px}
table{border-collapse:collapse;width:100%;background:#fff;margin-top:12px}
th,td{border:1px solid #ddd;padding:8px;vertical-align:top;text-align:left}
th{background:#1f5c46;color:#fff;font-weight:600;font-size:13px}
.sum td{text-align:center}.sum td:first-child,.sum td:nth-child(2){text-align:left}
tr.after td{background:#eef7f1}
.side td.out,.side td.prompt{font-size:17px;font-family:"Segoe UI","Noto Naskh Arabic",Tahoma,sans-serif}
.side td.out{width:32%}.side td.prompt{width:18%;color:#444}
td.pid{white-space:nowrap;font-weight:600}td.pid small{font-weight:400;color:#666}
td.note{font-size:13px;color:#444;width:14%}
.chips{direction:ltr;margin-top:8px}
.chip{display:inline-block;font-size:11px;padding:1px 6px;margin:2px;border-radius:9px;background:#e4efe9;color:#1f5c46}
.chip.bad{background:#fbe3e0;color:#9b2c1f}
.err{color:#9b2c1f}.muted{color:#999}
b.m{display:none;color:#c2410c;font-weight:700}
body.show b.m{display:inline}
.box{background:#fff;border:1px solid #ddd;padding:12px 16px;max-width:900px}
</style></head><body>
<h1>Mizaj eval: before vs after the skill</h1>
<p class="lead">Each model answered the same 10 Arabic prompts two times. <b>Before</b>: system prompt
"You are a helpful assistant." <b>After</b>: system prompt is SKILL.md. Temperature 0, one run each,
so the numbers are indicative, not statistics.</p>
<div class="box">
<label><input type="checkbox" onchange="document.body.classList.toggle('show',this.checked)">
Show hidden direction marks (⟨ = LRI U+2066, ⟩ = PDI U+2069)</label>
<p><b>Facts</b> (measured by code): all columns in the table below. <b>Judgment</b>: the
"Naturalness note" column only.</p>
</div>
<h2>Summary (average per answer)</h2>
{{SUMMARY}}
{{SECTIONS}}
</body></html>
"""


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    results = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    prompts = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))
    notes_path = HERE / "notes.json"
    notes = json.loads(notes_path.read_text(encoding="utf-8")) if notes_path.exists() else {}
    page, rows = build(results, prompts, notes)
    (HERE / "report.html").write_text(page, encoding="utf-8")
    print("| Model | Run | Answers | Errors | " + " | ".join(n for _, n, _ in COLS) + " |")
    print("|" + "---|" * (4 + len(COLS)))
    for r in rows:
        print(f"| {r['model']} | {r['cond']} | {r['n']} | {r['errors']} | "
              + " | ".join(str(r[k]) for k, _, _ in COLS) + " |")
    print(f"wrote {HERE / 'report.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
