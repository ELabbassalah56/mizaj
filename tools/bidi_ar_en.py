#!/usr/bin/env python3
"""bidi_ar_en.py — make mixed Arabic/English text render in the right order.

Wraps English runs (terms, brands, code, numbers+units, versions, prices) in
Unicode First-Strong Isolates (U+2066…U+2069) by default, so a sentence like

    السعر $5,000 شامل الـVAT.

does not get reordered by the Unicode Bidi Algorithm into visual garbage.

No dependencies. Python 3.8+.

Library use:
    from bidi_ar_en import wrap, check
    safe = wrap("السعر $5,000 شامل الـVAT.")
    print(safe)                      # السعر ⁦$5,000⁩ شامل الـ⁦VAT⁩.
    for issue in check(safe):        # lint existing mixed text
        print(issue)

CLI use:
    python bidi_ar_en.py < input.txt > output.txt
    python bidi_ar_en.py --mode html < input.txt     # <span dir="ltr">…</span>
    python bidi_ar_en.py --mode lrm  < input.txt     # U+200E at run edges
    python bidi_ar_en.py --check    < input.txt      # report runs, change nothing
    python bidi_ar_en.py --strip    < input.txt      # remove isolates
    python bidi_ar_en.py --demo                       # self-test with examples
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from typing import List, Tuple

LRI = "\u2066"  # LEFT-TO-RIGHT ISOLATE
PDI = "\u2069"  # POP DIRECTIONAL ISOLATE
LRM = "\u200e"  # LEFT-TO-RIGHT MARK
RLM = "\u200f"  # RIGHT-TO-LEFT MARK

# Broad candidate run: Latin/digit-led, tech punctuation, spaces between
# Latin-led words ("error handling", "API Gateway", "npm install"). Arabic
# letters are not in the class, so a run stops at the first Arabic letter.
#
# Digits include ASCII, Arabic-Indic (U+0660-0669) and Extended Arabic-Indic
# (U+06F0-06F9). A digit-group separator (",", Arabic comma U+060C, Arabic
# thousands U+066C, Arabic decimal U+066B) joins the run only when a digit is
# on both sides, so "$5,000" and "1.000,50" stay whole but "$5, then" keeps
# its sentence comma outside the run.
_DIGIT = "0-9\u0660-\u0669\u06F0-\u06F9"
_START = rf"[\$A-Za-z{_DIGIT}(/]"
_BODY = (
    rf"(?:[A-Za-z{_DIGIT}_.'’+#/&%@():\-]"
    rf"|(?<=[{_DIGIT}])[,\u060C\u066B\u066C](?=[{_DIGIT}]))*"
)
_RUN = re.compile(rf"{_START}{_BODY}(?:[ \t]+{_START}{_BODY})*")

_TRAILING = ".,;:!?،؛"
_HAS_LATIN = re.compile(r"[A-Za-z]")
_HAS_TECH = re.compile(r"[%$.,/:#+&@_-]")
_PROTECTED = re.compile(
    r"(\u2066.*?\u2069)"                      # existing isolates
    r"|(<span\b[^>]*\bdir=[\"']?ltr[\"']?[^>]*>.*?</span>)"  # existing spans
    r"|(```.*?```)",                           # fenced code blocks
    re.DOTALL | re.IGNORECASE,
)
_TAG = re.compile(r"(<[^>]+>)")


def _trim(candidate: str) -> str:
    """Drop sentence punctuation that belongs to the Arabic clause."""
    end = len(candidate)
    while end and candidate[end - 1] in _TRAILING:
        end -= 1
    start = 0
    while start < end and candidate[start] in ".,;:!?،؛":
        start += 1
    return candidate[start:end]


def _worth_wrapping(run: str) -> bool:
    """Skip bare digits/single symbols that don't need direction protection."""
    if _HAS_LATIN.search(run):
        return True
    if run.startswith("$") or _HAS_TECH.search(run):
        return True
    return False  # e.g. a lone "3" in "الفصل 3"


def _wrap_run(run: str, mode: str) -> str:
    if mode == "html":
        return f'<span dir="ltr">{html.escape(run, quote=False)}</span>'
    if mode == "lrm":
        return f"{LRM}{run}{LRM}"
    return f"{LRI}{run}{PDI}"


def _process_plain(text: str, mode: str, skip_tags: bool) -> Tuple[str, int]:
    count = 0

    def repl(match: re.Match) -> str:
        nonlocal count
        raw = match.group(0)
        run = _trim(raw)
        if not run or not _worth_wrapping(run):
            return raw
        leading = raw[: raw.index(run)] if run in raw else ""
        trailing = raw[len(leading) + len(run):]
        count += 1
        return f"{leading}{_wrap_run(run, mode)}{trailing}"

    if skip_tags:
        parts = _TAG.split(text)
        for i in range(0, len(parts), 2):
            parts[i] = _RUN.sub(repl, parts[i])
        return "".join(parts), count
    return _RUN.sub(repl, text), count


def wrap(text: str, mode: str = "isolates") -> str:
    """Wrap unprotected English runs. mode: isolates | html | lrm."""
    if mode not in {"isolates", "html", "lrm"}:
        raise ValueError("mode must be 'isolates', 'html', or 'lrm'")
    out: List[str] = []
    pos = 0
    for protected in _PROTECTED.finditer(text):
        chunk = text[pos: protected.start()]
        processed, _ = _process_plain(chunk, mode, skip_tags=(mode == "html"))
        out.append(processed)
        out.append(protected.group(0))
        pos = protected.end()
    processed, _ = _process_plain(text[pos:], mode, skip_tags=(mode == "html"))
    out.append(processed)
    return "".join(out)


def check(text: str) -> List[str]:
    """Lint mixed text; return human-readable issues (empty list = clean)."""
    issues: List[str] = []
    for lineno, line in enumerate(text.splitlines() or [text], 1):
        protected_spans = [m.span() for m in _PROTECTED.finditer(line)]
        for m in _RUN.finditer(line):
            if any(a <= m.start() < b for a, b in protected_spans):
                continue
            run = _trim(m.group(0))
            if not run or not _worth_wrapping(run):
                continue
            before = line[m.start() - 1] if m.start() else ""
            after = line[m.end()] if m.end() < len(line) else ""
            touches = any(c in "%$.,/:#-()0123456789" for c in (before + run + after))
            if touches:
                issues.append(
                    f"line {lineno}: unprotected run touches punctuation/digits: "
                    f"…{line[max(0, m.start()-12): m.end()+12]}…"
                )
            if re.search(r"[.,!?]\s*[؀-ۿ]", line[m.end(): m.end() + 3]):
                issues.append(
                    f"line {lineno}: ASCII punctuation after English run before "
                    f"Arabic text; use ، ؛ ؟ instead"
                )
    return issues


def strip_isolates(text: str) -> str:
    return text.replace(LRI, "").replace(PDI, "").replace(LRM, "").replace(RLM, "")


_DEMO = [
    ("السعر $5,000 شامل الـVAT.", "السعر ⁦$5,000⁩ شامل الـ⁦VAT⁩."),
    ("شغل npm install وبعدين node server.js", "شغل ⁦npm install⁩ وبعدين ⁦node server.js⁩"),
    ("الدقة 99.9% على الـtest set", "الدقة ⁦99.9%⁩ على الـ⁦test set⁩"),
    ("هل جرّبت الـdark mode؟", "هل جرّبت الـ⁦dark mode⁩؟"),
    ("الفصل 3 فيه الدرس", "الفصل 3 فيه الدرس"),  # bare digit: untouched
    # Digit-group separators stay inside one run.
    ("المبلغ 1,234.56 دولار", "المبلغ ⁦1,234.56⁩ دولار"),
    ("المبلغ $1,234,567 بالضبط", "المبلغ ⁦$1,234,567⁩ بالضبط"),
    ("المبلغ $5،000 فقط", "المبلغ ⁦$5،000⁩ فقط"),            # Arabic comma
    ("المبلغ 1.000,50 يورو", "المبلغ ⁦1.000,50⁩ يورو"),      # European format
    ("المبلغ $٥٬٠٠٠ فقط", "المبلغ ⁦$٥٬٠٠٠⁩ فقط"),            # Arabic-Indic + U+066C
    ("النسبة ١٢٫٥% تقريباً", "النسبة ⁦١٢٫٥%⁩ تقريباً"),        # Arabic decimal U+066B
    ("المبلغ $۵,۰۰۰ فقط", "المبلغ ⁦$۵,۰۰۰⁩ فقط"),            # Extended Arabic-Indic
    # Sentence punctuation stays outside the run.
    ("دفعت $5, then خلصت", "دفعت ⁦$5⁩, ⁦then⁩ خلصت"),
    ("دفعت $5,000، وبعدين خلصت", "دفعت ⁦$5,000⁩، وبعدين خلصت"),
    ("السعر $5,000.", "السعر ⁦$5,000⁩."),
    ("الفصل ٣ فيه الدرس", "الفصل ٣ فيه الدرس"),              # bare Arabic-Indic digit
]


def _demo() -> int:
    failures = 0
    for source, expected in _DEMO:
        got = wrap(source)
        ok = got == expected
        failures += 0 if ok else 1
        print(("PASS" if ok else "FAIL"), "|", source)
        if not ok:
            print("  expected:", expected.encode("unicode_escape").decode())
            print("  got     :", got.encode("unicode_escape").decode())
    print("html:", wrap("السعر $5,000 شامل الـVAT.", mode="html"))
    return 1 if failures else 0


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mode", choices=["isolates", "html", "lrm"], default="isolates")
    parser.add_argument("--check", action="store_true", help="lint only; print issues")
    parser.add_argument("--strip", action="store_true", help="remove direction marks")
    parser.add_argument("--demo", action="store_true", help="run self-test")
    args = parser.parse_args(argv)

    if args.demo:
        return _demo()

    text = sys.stdin.read()
    if args.strip:
        sys.stdout.write(strip_isolates(text))
    elif args.check:
        issues = check(text)
        sys.stdout.write("\n".join(issues) + ("\n" if issues else "clean\n"))
        return 1 if issues else 0
    else:
        sys.stdout.write(wrap(text, mode=args.mode))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
