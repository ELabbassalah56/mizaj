# How to test Mizaj yourself

Three parts to test. Do them in this order. Each part has a "pass" check.

| Part | What you test | Time |
|---|---|---|
| A. Web app | The BiDi fixer in your browser | 3 min |
| B. Command-line tool and tests | `tools/bidi_ar_en.py` and the unit tests | 2 min |
| C. Skill with AI models | Model answers without and with the skill | 15–30 min per model |

---

## A. Web app

1. Open `index.html` in your browser (double-click it). No server needed.
2. Go to **BiDi fixer**.
3. Paste one line from the table into the input box.
4. Click **Fix text**. Look at the output and the live RTL preview.
5. Click **Check text** on the original line.

| # | Paste this | Expected output after Fix (⟨ ⟩ = invisible isolate marks) | Status |
|---|---|---|---|
| 1 | `السعر $5,000 شامل الـVAT.` | `السعر ⟨$5,000⟩ شامل الـ⟨VAT⟩.` | Works |
| 2 | `المبلغ $٥٬٠٠٠ فقط` | `المبلغ ⟨$٥٬٠٠٠⟩ فقط` | Works |
| 3 | `الفصل 3 فيه الدرس` | no change (bare digit is safe) | Works |
| 4 | `افتح https://example.com/docs للتفاصيل` | the URL in one run | Works |
| 5 | `جرّب الميزة (beta) اليوم` | `⟨(beta)⟩` | Works |
| 6 | ``شغّل `npm install` الأول`` | marks go **inside** the backticks | Known bug |
| 7 | Check on `السعر $5,000.` | Check says "clean", but the price is not isolated | Known bug |
| 8 | Check on `الـAPI شغال, جرّبه` | Check says "clean", but `,` should be `،` | Known bug |

**Pass:** rows 1–5 give the expected output. Rows 6–8 are known bugs in
`docs/ROADMAP.md`; they are not new failures.

---

## B. Command-line tool and tests

Open PowerShell in the project folder and run:

```powershell
python tools/bidi_ar_en.py --demo
```

```powershell
python -m unittest discover tests
```

```powershell
node tests/test_script_parity.mjs
```

**Pass:** only `PASS` lines, then `OK`, then `all 32 parity checks passed`.

If Arabic shows as `???` in the terminal, run this first:

```powershell
$env:PYTHONIOENCODING='utf-8'
```

---

## C. Skill with AI models (before vs after)

The eval asks each model the same 10 Arabic prompts two times:

| Run | System prompt |
|---|---|
| Before | `You are a helpful assistant.` |
| After | the full text of `SKILL.md` |

The prompts are in `eval/prompts.json`. They contain prices, versions, %,
units, a URL, parentheses, code, Arabic-Indic digits and 4 dialects.

### C1. Local model (free): LM Studio or Ollama

1. Start the local server and load a model:

```powershell
lms server start
```

```powershell
lms load qwen/qwen3-4b-thinking-2507 -c 16384 --identifier qwen3-4b -y
```

   Use a context of at least 8,000 tokens. SKILL.md is about 3,000 tokens.

2. Run the eval:

```powershell
python eval/run_eval.py --provider openai --base-url http://localhost:1234/v1 --model qwen3-4b --label "Qwen3 4B (local)"
```

   For Ollama use `--base-url http://localhost:11434/v1` and the Ollama model name.

### C2. Claude through Claude Code (uses your Claude plan)

```powershell
python eval/run_eval.py --provider claude-cli --model sonnet --label "Claude Sonnet"
```

The script runs Claude with only our system prompt: no tools, no settings,
no MCP servers. So "before" is the bare model.

### C3. A model you only have in a web chat (ChatGPT, Gemini, ...)

1. Make a template:

```powershell
python eval/run_eval.py --make-template chatgpt-web
```

2. Open `eval/manual/chatgpt-web.json`. For each prompt:
   - **before**: new chat, paste the prompt, copy the answer into `"before"`.
   - **after**: new chat, paste all of `SKILL.md` first, then the prompt,
     copy the answer into `"after"`.
3. Import it:

```powershell
python eval/run_eval.py --import eval/manual/chatgpt-web.json
```

   Note: copy-paste from a web chat can remove the invisible isolate marks.
   Then "after" looks worse than it is.

### C4. Make the report

```powershell
python eval/report.py
```

Open `eval/report.html`. It shows a summary table and, per model, the
before and after answers side by side in RTL. Tick **Show hidden direction
marks** to see the isolates.

### What the numbers mean

| Column | Meaning | Good value |
|---|---|---|
| BiDi risk (sum) | risky runs + ASCII punctuation + glued ال + unbalanced isolates | 0 |
| Risky runs not isolated | English runs with digits or symbols (`$5,000`, `v2.4.1`, a URL), or ASCII `, ; ? ! : ( )` right after them, with no isolate | 0 |
| Runs isolated by the model | how many times the model wrapped a run itself | higher after |
| ASCII , ; ? in Arabic clause | should be `، ؛ ؟` | 0 |
| ال glued to English | `الAPI` instead of `الـAPI` | 0 |
| --check issues (weak) | the tool's own linter; it misses some cases | 0 |
| Share of English words | context only; very high means "ping-pong" switching | low |

**Facts vs judgment:** all columns are measured by code. The
"Naturalness note" column is a human judgment, from `eval/notes.json`.
10 prompts with one run each give an indication, not statistics.

---

### ملخص بالعربي

- **الموقع:** افتح `index.html`، الصق الجمل في جدول A، واضغط Fix. الصفوف ١ إلى ٥ لازم تشتغل. الصفوف ٦ إلى ٨ أخطاء معروفة.
- **الأداة:** شغّل الأوامر الثلاثة في B. لازم تشوف PASS و OK فقط.
- **الموديلات:** شغّل `eval/run_eval.py` لكل موديل، وبعدين `eval/report.py`، وافتح `eval/report.html` عشان تقارن قبل وبعد الـskill.
