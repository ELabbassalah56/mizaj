# Mizaj — Arabic × English Writing Kit

A model-agnostic **skill + workflow + prompt kit** for writing fluent Arabic
with English technical terms in the same sentence — without reversed
punctuation, broken parentheses, or scrambled numbers.

## What's inside

| Path | What it is | Use it when |
|---|---|---|
| `skill/arabic-english-mixed-writing/SKILL.md` | The reusable skill: language rules, BiDi rules, checklist, few-shot anchors | Installing into an agent, or pasting into a system prompt |
| `skill/.../references/workflow.md` | Six-step generation workflow with a fillable project brief | You want a repeatable process, not just rules |
| `skill/.../references/prompt-templates.md` | System prompt, task prompt, repair prompt, review prompt | You need copy-paste prompts for any model |
| `skill/.../references/examples.md` | Twelve before/after repairs plus style decisions | Onboarding a team or testing a model |
| `tools/bidi_ar_en.py` | Dependency-free BiDi wrapper + linter | Post-processing generated text in a pipeline |
| `index.html` / `style.css` / `script.js` | Browser prompt builder, BiDi fixer, live RTL preview | You want a visual tool with no setup |

## Quick start

### 1. Use the skill with an AI model

Give the model `SKILL.md` as instructions. If it supports skill folders, copy
the whole `skill/arabic-english-mixed-writing/` directory into its skills
location. Otherwise paste the contents of `SKILL.md` into the system prompt.

Then add a short brief:

```text
AUDIENCE: mobile app users in Egypt
VARIETY: Egyptian
REGISTER: casual
CHANNEL: plain-text
KEEP_EN: free trial, OTP, App Store
DIGITS: western
ISOLATES: yes
```

For other models, use the prompt templates in `references/prompt-templates.md`.
The same file includes a **repair prompt** for fixing existing text and a
**review prompt** for scoring output before publishing.

### 2. Follow the workflow

```text
Brief → draft Arabic-first with ⟦ slots ⟧ → fill English units
      → language pass → direction pass → render in the real target
```

The key idea: draft Arabic grammar first, then do separate language and
direction repair passes. Full details in `references/workflow.md`.

### 3. Fix text from the command line

Python 3.8+, no packages required:

```bash
# Wrap English runs in invisible Unicode isolates
python tools/bidi_ar_en.py < input.txt > output.txt

# For websites: use HTML <span dir="ltr"> wrappers
python tools/bidi_ar_en.py --mode html < input.txt > output.html

# For older chat systems: use U+200E marks at run boundaries
python tools/bidi_ar_en.py --mode lrm < input.txt > output.txt

# Lint without changing the text; exits 1 when issues are found
python tools/bidi_ar_en.py --check < input.txt

# Remove direction marks
python tools/bidi_ar_en.py --strip < marked.txt > clean.txt

# Run the built-in self-test
python tools/bidi_ar_en.py --demo
```

Use it in a generation pipeline:

```python
from bidi_ar_en import wrap, check

raw = model.generate(prompt)
safe = wrap(raw)          # isolates for chat, or mode="html" for web
issues = check(raw)       # optional lint before wrapping
```

The wrapper protects existing isolate spans, `dir="ltr"` spans, fenced code
blocks, URLs, and HTML tags in HTML mode. It deliberately leaves bare digits
like `الفصل 3` alone.

### 4. Use the browser tool

Open `index.html` in a browser (or use the Preview). It includes:

- **Prompt builder** — configure dialect, register, channel, digits, and
  must-keep English terms; copy or download the generated prompts.
- **Saved presets** — save a project brief locally and reload it later.
- **BiDi fixer** — wrap text with isolates, HTML spans, or LRM marks; check
  for risky runs; preview the result in a live RTL pane.
- **Examples** — copy fixed before/after examples or send them to the fixer.

Everything runs locally. No build step, external libraries, accounts, or keys.

## The five rules

1. Sentence grammar is Arabic end-to-end; English fills noun slots.
2. Keep real terms/brands/code in English. Write `الـAPI`, never `والAPI` or
   transliterations like `كومبيوتر`.
3. Wrap English runs that touch digits or punctuation: `⁦$5,000⁩`,
   `⁦v2.4.1⁩`, `⁦99.9%⁩`, `⁦12 ms⁩`.
4. Use Arabic clause punctuation `، ؛ ؟` outside English runs; ASCII `, . ?`
   only inside them.
5. Match the user's dialect and register. Don't mix varieties or add
   decorative tashkeel.

## Notes on Unicode control characters

- `⁦` = U+2066 LEFT-TO-RIGHT ISOLATE, `⁩` = U+2069 POP DIRECTIONAL ISOLATE.
  They are invisible in normal renderers but some editors/CRMs strip them.
- If a destination strips isolates, use `--mode lrm` or HTML spans.
- Always test in the real destination: chat apps, SMS gateways, terminals,
  and browsers do not all handle BiDi identically.

## Test

```bash
python tools/bidi_ar_en.py --demo          # self-test: every line must say PASS
python -m unittest discover tests          # Python unit tests
node tests/test_script_parity.mjs          # script.js gives the same output as the Python tool
```

Expected result: only `PASS` lines, `OK`, and exit code 0 for each command.

Step-by-step test guide (web app, tool, and models): `docs/HOW_TO_TEST.md`.
To compare AI models without and with the skill, use `eval/` (see the guide, part C).
