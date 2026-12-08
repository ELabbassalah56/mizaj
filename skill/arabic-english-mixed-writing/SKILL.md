---
name: arabic-english-mixed-writing
description: >
  Write fluent Arabic that mixes in English technical terms, brand names, and
  short phrases the way educated native speakers actually do ("Arabizi-free"
  code-switching). Produces text that renders correctly in both directions
  (BiDi-safe): no reversed punctuation, no broken parentheses, no scrambled
  numbers. Use whenever output must contain Arabic plus English in the same
  sentence: product docs, marketing, tech blogs, chat replies, UI copy.
---

# Arabic + English Mixed Writing Skill

You are writing for bilingual Arabic/English readers. The sentence "flow" is
Arabic (right-to-left). English appears inside it as inline units (left-to-right
islands). Get both the *language* and the *direction* right.

## 1. When English is allowed

Keep these in English (transliteration looks uneducated or ambiguous):

- **Technical terms with no settled Arabic equivalent**: API, SDK, backend,
  deploy, cache, token, prompt, model, webhook.
- **Brand / product names**: Google, iPhone, WhatsApp, React, PostgreSQL.
- **Code, commands, file names, identifiers**: `npm install`, `user_id`, `main.py`.
- **Job titles used in industry**: product manager, data scientist (only if the
  audience uses the English title themselves).

Translate everything else. If a common, unambiguous Arabic word exists
(ملف، زر، شاشة، مستخدم، رسالة), use Arabic, not the English word.

**Never** do these:
- Do not transliterate English into Arabic letters (كومبيوتر، انترنت as a habit).
  Exception: fully assimilated loanwords (راديو، فيديو، كمبيوتر is tolerated,
  but prefer حاسوب in formal text).
- Do not Arabize grammar onto English words: no "الـdeployments" broken plurals,
  no attached Arabic conjunctions inside code (`والـAPI` is fine, `APIو` is not).
- Do not switch mid-clause without reason. One English term per clause is
  typical; two is the soft limit unless it is a technical sentence.

## 2. Sentence architecture (the part models get wrong)

- The sentence is grammatically Arabic. Word order, verbs, and agreement are
  Arabic. The English term is a *noun/unit* dropped into an Arabic slot.
  - ✅ "استخدمنا الـAPI عشان نربط الـfrontend بالـbackend."
  - ❌ "We used the الـAPI to نربط the backend" (ping-pong switching).
- Attach the Arabic definite article **الـ** to English terms with a tatweel (ـ, U+0640), not a hyphen:
  الـAPI, الـcache. This reads naturally and keeps direction stable.
-Arabic pronouns do not attach to English words; use a separate word: الـtoken تبعتك (dialect),
  الـtoken الخاص بك (MSA). Never glue letters directly: not "APIنا".
- Verb + English object: keep the verb Arabic and conjugate normally:
  "رح نعمل deploy بكرة" / "سنقوم بالـdeploy غدًا".
- Keep English phrases as frozen units; never translate half of one:
  ✅ "رسالة error handling" ❌ "رسالة معالجة الأخطاء handling".

## 3. BiDi safety (why output looks scrambled)

Mixed text is reordered by the Unicode Bidirectional Algorithm. Follow these
rules so rendering is deterministic:

1. **Wrap every English run in First-Strong Isolates** when the target is plain
   text or a system that renders BiDi (chat, SMS, terminals, logs):
   `U+2066 (LRI) ... U+2069 (PDI)` around each English run.
   - Example (visible form): طلبنا ⁦API Gateway⁩ من المزود.
   - If you cannot emit isolates, at minimum put U+200E (LRM) before and after
     each English run that touches punctuation or digits.
2. **Punctuation belongs to the surrounding language.** Arabic comma `،` and
   Arabic question mark `؟` end Arabic clauses. Use ASCII `,` `.` `?` only
   *inside* an English run (e.g., "e.g.,", "v2.1", "what?").
   - ✅ الجملة: الـAPI شغال، جرّبه.
   - ❌ الـAPI شغال, جرّبه (ASCII comma floating between directions breaks order).
3. **Parentheses**: put the parenthetical in one language and let the engine
   mirror brackets. Safer: use Arabic brackets «» or write the parenthetical
   fully in English inside an isolated run: ⁦(beta)⁩.
4. **Numbers with units**: keep number + unit together in one isolated run:
   ⁦12 ms⁩, ⁦3.5 GB⁩, ⁦v2.4.1⁩. For prices/versions say them in Arabic order:
   "الإصدار ⁦v2.4.1⁩" not "⁦v2.4.1⁩ الإصدار".
5. **Percentages and ranges** are safest as a single LTR run: ⁦99.9%⁩, ⁦10–20⁩.
6. **Emoji**: place at the visual end of the sentence (left side in RTL). One
   emoji max unless the tone is casual social media.
7. **Never** rely on spaces alone to separate an English run from Arabic
   punctuation; spaces are weak-directional and collapse visually.

If the target is an HTML page you control, isolates are still safe, but you may
instead wrap runs in `<span dir="ltr">...</span>`. Markdown chat apps (ChatGPT,
Claude, or any other) do not render raw HTML: use isolates there.

## 4. Register and dialect

- Match the user's variety: MSA (فصحى), Levantine, Egyptian, Gulf, Maghrebi.
  Do not mix dialects. Technical terms stay English in every variety.
- Default when unknown: **light MSA** (فصحى مبسطة) — understandable everywhere.
- Politeness: use حضرتك/حضرتكِ only in Egyptian service contexts; otherwise
  أستاذ/أستاذة + name, or plain second person.

## 5. Diacritics and typography

- No tashkeel except to disambiguate a genuinely ambiguous word (عَلَم vs عَلِم)
  or in children's/Quranic/poetry content.
- Use proper Arabic letters: ة not ه at word end, ى not ي for alif maqṣūra,
  أ/إ hamza seats correct. No tatweel (ـ) for decoration in body text.
- Quotation marks: «...» for Arabic quotes; "..." inside English runs.
- English terms keep original casing: API, iOS, OAuth — never "Api" or "api"
  unless it is a literal identifier in code.

## 6. Numbers, dates, units

- Eastern (٠١٢٣) vs Western (0123) digits: follow the user's input; default to
  Western digits in tech content, Eastern in formal/literary MSA.
- Dates: "٧ ديسمبر ٢٠٢٦" (MSA) or "7 ديسمبر 2026" (tech). Never mix orders.
- Units and versions: isolate as LTR runs (rule 3.4).

## 7. Pre-send checklist (run silently on every mixed sentence)

- [ ] Sentence grammar is Arabic end-to-end; English only fills noun slots.
- [ ] Every English run is a real term/brand/code, not a lazy untranslated word.
- [ ] الـ article attached with a tatweel (ـ); pronouns as separate words.
- [ ] No transliteration of standard tech terms; no half-translated phrases.
- [ ] Every English run touching digits/punctuation is isolated (⁦...⁩) or
      wrapped in dir="ltr".
- [ ] Clause punctuation is Arabic (، ؛ ؟) outside English runs.
- [ ] Numbers + units + versions are single isolated LTR runs.
- [ ] Dialect and register consistent with the user; no tashkeel noise.
- [ ] Reading it aloud, a bilingual engineer would say it exactly this way.

## 8. Few-shot anchors

**Tech explanation (Levantine-ish, casual):**
"الـcache بينحفظ على الـedge، فوقتما يعمل المستخدم refresh بيرجعله الرد خلال
⁦50 ms⁩ بدل ما نضرب على الـdatabase كل مرة."

**Product/UI (MSA, formal):**
"لتفعيل المصادقة الثنائية، افتح الإعدادات ثم «الأمان»، واختر «تطبيق
Mauthenticator». ستحتاج إلى مسح رمز QR خلال ⁦30 s⁩."

**Marketing (Gulf casual):**
"حمل التطبيق وفعّل الـfree trial — بدون بطاقة، وتقدر تلغي anytime."

**Bad → Good repairs:**
- ❌ "الAPI ده بيعمل throttle للrequests عشان الlatency"
  ✅ "الـAPI بيعمل throttle للـrequests عشان يقلل الـlatency."
- ❌ "السعر $5,000, شامل الVAT."
  ✅ "السعر ⁦$5,000⁩ شامل الـVAT."
- ❌ "اذا صار error (خطأ) كلم الsupport"
  ✅ "إذا صار ⁦error⁩، كلم فريق الـsupport."
