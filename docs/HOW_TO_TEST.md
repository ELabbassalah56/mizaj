# How to test Mizaj yourself

Do the steps in order. All commands are for **Windows PowerShell**. Run them
in the project folder (`E:\mizaj`). Each step has a **Pass** check.

| Part | Steps | Time |
|---|---|---|
| Setup | 1–2 | 2 min |
| Web app | 3–5 | 3 min |
| Tool and tests | 6–8 | 2 min |
| Models: before vs after | 9–15 | 15–40 min per model |

---

## Setup

**Step 1. Get the branch with the eval** (until PR 3 is merged):

```powershell
cd E:\mizaj
```

```powershell
git fetch origin
```

```powershell
git checkout claude/model-eval
```

```powershell
git pull
```

**Step 2. Make Arabic print correctly in this PowerShell window:**

```powershell
$env:PYTHONIOENCODING='utf-8'
```

Do this again each time you open a new PowerShell window.

---

## Web app

**Step 3.** Double-click `index.html`. No server needed.

**Step 4.** Go to **BiDi fixer**. Paste one line from the table into the
input box, then click **Fix text**. Look at the output and the live RTL preview.
(⟨ ⟩ below = invisible isolate marks.)

| # | Paste this | Expected after Fix | Status |
|---|---|---|---|
| 1 | `السعر $5,000 شامل الـVAT.` | `السعر ⟨$5,000⟩ شامل الـ⟨VAT⟩.` | Works |
| 2 | `المبلغ $٥٬٠٠٠ فقط` | `المبلغ ⟨$٥٬٠٠٠⟩ فقط` | Works |
| 3 | `الفصل 3 فيه الدرس` | no change (a bare digit is safe) | Works |
| 4 | `افتح https://example.com/docs للتفاصيل` | the URL in one run | Works |
| 5 | `جرّب الميزة (beta) اليوم` | `⟨(beta)⟩` | Works |
| 6 | ``شغّل `npm install` الأول`` | marks go **inside** the backticks | Known bug |

**Step 5.** Paste a line, then click **Check text** (not Fix).

| # | Paste this | Correct answer | What the app says |
|---|---|---|---|
| 7 | `السعر $5,000, شامل الVAT?` | 2 issues | 2 issues (works) |
| 8 | `السعر $5,000.` | price not isolated | "clean" (known bug) |
| 9 | `الـAPI شغال, جرّبه` | `,` should be `،` | "clean" (known bug) |

**Pass:** rows 1–5 and 7 are as expected. Rows 6, 8, 9 are known bugs
(`docs/ROADMAP.md`), not new failures.

---

## Tool and tests

**Step 6.**

```powershell
python tools/bidi_ar_en.py --demo
```

**Pass:** 16 `PASS` lines, no `FAIL`.

**Step 7.**

```powershell
python -m unittest discover tests
```

**Pass:** the last line is `OK`.

**Step 8.**

```powershell
node tests/test_script_parity.mjs
```

**Pass:** the last line is `all 32 parity checks passed`.

---

## Models: before vs after the skill

The eval asks each model the same 10 Arabic prompts (`eval/prompts.json`)
two times:

| Run | System prompt |
|---|---|
| Before | `You are a helpful assistant.` |
| After | the full text of `SKILL.md` |

The prompts contain prices, versions, %, units, a URL, parentheses, code,
Arabic-Indic digits and 4 dialects. Answers are saved in `eval/results.json`.
If you run the same model again, the new answers replace the old ones.

### Qwen in LM Studio (free, local)

**Step 9. Start LM Studio's server and load the model:**

```powershell
lms server start
```

```powershell
lms load qwen/qwen3-4b-thinking-2507 -c 16384 --identifier qwen3-4b -y
```

`-c 16384` is important: SKILL.md is long, and a small context cuts it.

**Step 10. Run the eval:**

```powershell
python eval/run_eval.py --provider openai --base-url http://localhost:1234/v1 --model qwen3-4b --label "Qwen3 4B Thinking (local)" --max-tokens 12000
```

It prints one line per answer, 20 lines in total. A thinking model is slow
(1–3 min per answer). `--max-tokens 12000` stops it from using all tokens
on thinking.

**Pass:** no line says `ERROR`. If one does, run only that prompt again,
for example:

```powershell
python eval/run_eval.py --provider openai --model qwen3-4b --label "Qwen3 4B Thinking (local)" --max-tokens 12000 --conditions after --only p07
```

For **Ollama**, use `--base-url http://localhost:11434/v1` and the model
name from `ollama list`.

### Claude through the Claude Code CLI (uses your Claude plan)

The script runs `claude -p` with only our system prompt: no tools, no
settings, no MCP servers, in an empty folder. So "before" is the bare model.

**Step 11. Test with one prompt first (2 calls):**

```powershell
python eval/run_eval.py --provider claude-cli --model sonnet --label "Claude Sonnet" --only p01
```

**Pass:** 2 lines with `chars`, no `ERROR`.

**Step 12. Run all prompts (20 calls):**

```powershell
python eval/run_eval.py --provider claude-cli --model sonnet --label "Claude Sonnet"
```

For other Claude models, change `--model` and `--label`, for example
`--model opus --label "Claude Opus"` or `--model haiku --label "Claude Haiku"`.

### ChatGPT, Gemini or another web chat (copy and paste)

**Step 13. Make a template** (change the name for each model):

```powershell
python eval/run_eval.py --make-template chatgpt-web
```

**Step 14. Fill it in.** Open `eval/manual/chatgpt-web.json`. For each prompt:

1. **before**: open a new chat, paste the `prompt`, copy the answer into `"before"`.
2. **after**: open a new chat, paste all of `SKILL.md` first, then the
   `prompt`. Copy the answer into `"after"`.

Then import it:

```powershell
python eval/run_eval.py --import eval/manual/chatgpt-web.json
```

Note: copy and paste from a web page can remove the invisible isolate
marks. Then "after" can look worse than it really is.

### Report

**Step 15. Build and open the report:**

```powershell
python eval/report.py
```

```powershell
start eval/report.html
```

The report shows:

- a summary table, one row per model and run (before / after)
- per model, the before and after answers side by side in RTL

Tick **Show hidden direction marks** to see the isolates.

Optional: write your own naturalness notes in `eval/notes.json`
(`{"model label": {"p01": "note", ...}}`), then run step 15 again.

### What the numbers mean

| Column | Meaning | Good value |
|---|---|---|
| BiDi risk (sum) | risky runs + ASCII punctuation + glued ال + unbalanced isolates | 0 |
| Risky runs not isolated | English runs with digits or symbols (`$5,000`, `v2.4.1`, a URL), or ASCII `, ; ? ! : ( )` right after them, with no isolate | 0 |
| All English runs not isolated | context only: plain words like `الـAPI` count here | — |
| Runs isolated by the model | how many times the model wrapped a run itself | higher after |
| ASCII , ; ? in Arabic clause | should be `، ؛ ؟` | 0 |
| ال glued to English | `الAPI` instead of `الـAPI` | 0 |
| --check issues (weak) | the tool's own linter; it misses some cases | 0 |
| Share of English words | context only; very high means "ping-pong" switching | low |

**Facts vs judgment:** all columns are measured by code. The
"Naturalness note" column is a human judgment. 10 prompts with one run
each give an indication, not statistics.

---

### ملخص بالعربي

١. هات الفرع `claude/model-eval` (الخطوة ١).
٢. افتح `index.html`، والصق الجمل في جدولَي الخطوة ٤ و٥. الصفوف ٦ و٨ و٩ أخطاء معروفة.
٣. شغّل أوامر الخطوات ٦ إلى ٨. لازم تشوف PASS و OK فقط.
٤. شغّل `eval/run_eval.py` لكل موديل: Qwen (الخطوة ١٠)، وClaude (الخطوة ١١ ثم ١٢)، وChatGPT أو Gemini بالنسخ واللصق (الخطوة ١٣ و١٤).
٥. شغّل `eval/report.py` وافتح `eval/report.html` عشان تقارن قبل وبعد الـskill.
