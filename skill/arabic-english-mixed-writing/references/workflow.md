# Workflow: Generating Mixed Arabic–English Text

A pipeline any model can follow. Steps 1–2 are planning, 3 is drafting, 4–5 are
the two repair passes. Do not merge the passes — direction bugs and language
bugs have different fixes and models miss them when combined.

## Step 0 — Capture the brief (once per project)

Fill this block and keep it at the top of the conversation / system prompt:

```
AUDIENCE:   who reads this (engineers? shoppers? students?)
VARIETY:    MSA | Levantine | Egyptian | Gulf | Maghrebi
REGISTER:   formal | neutral | casual
CHANNEL:    chat | web UI (HTML) | docs | SMS | print
KEEP_EN:    terms that must stay English for this domain (comma list)
DIGITS:     western (0-9) | eastern (٠-٩)
ISOLATES:   yes (plain text/chat) | no, use <span dir="ltr"> (HTML)
```

## Step 1 — Draft in the target language first

Write the sentence fully in Arabic (or the chosen dialect), leaving a slot
marker `⟦ ⟧` wherever a technical term will go.

> "استخدمنا ⟦ ⟧ عشان نربط ⟦ ⟧ مع ⟦ ⟧."

This forces Arabic grammar instead of English word order with Arabic words.

## Step 2 — Fill slots with English units

- One English *unit* per slot: a term, brand, or short frozen phrase.
- Add الـ where the noun is definite: ⟦API⟧ → الـAPI.
- If a slot needs a full English clause ("out of memory"), mark the whole
  clause as one unit — never interleave.

## Step 3 — Draft output

Write the complete text, slots filled, natural register. Do not think about
BiDi yet.

## Step 4 — Language pass (lint with eyes)

Read aloud. Fix:
- Lazy untranslated words that have a normal Arabic equivalent.
- Glued prefixes/suffixes: `والAPI` → `والـAPI`, `tokenنا` → `الـtoken تبعنا`.
- Half-translated phrases: "رسالة error handling" → pick one language.
- Mixed dialects, wrong hamza/ة/ى, English casing (Api → API).

## Step 5 — Direction pass (deterministic)

For each maximal English run in the text, decide:

| Situation | Action |
|---|---|
| Channel = HTML (your own page) | wrap: `<span dir="ltr">run</span>` or trust isolates |
| Channel = Markdown chat (ChatGPT, Claude or any other) | wrap: `⁦run⁩`; never raw HTML |
| Channel = plain text/chat | wrap: `⁦run⁩` (U+2066/U+2069) |
| Run is only a plain word between Arabic letters, no adjacent punctuation/digits | may be left unwrapped |
| Run touches a digit, `%`, `.`, `,`, `-`, `(`, `)`, `/`, `:` | MUST be wrapped |
| Number+unit / version / price / range | one wrapped run: `⁦v2.4.1⁩` |

Then scan punctuation:
- ASCII `, . ? ! ;` only *inside* wrapped English runs.
- Arabic `، ؛ ؟ !` between Arabic clauses.
- Parenthetical content: one language; prefer «» for Arabic.

## Step 6 — Final read in a real renderer

Paste the result into the actual target (chat bubble, browser, phone). Verify:
- No word appears at the wrong end of the line.
- Numbers/versions read in the intended order.
- Line wraps don't strand punctuation on the opposite side.

If the target renders `⁦`/`⁩` visibly (some old systems), strip isolates and
use HTML spans or LRM (U+200E) at run edges instead.

## Repair loop

If a reviewer reports a scrambled sentence: isolate the sentence → re-run Step 4
→ re-run Step 5 → check whether the reviewer's app strips control characters
(WhatsApp, some CRMs) → switch to the span/LRM variant.
