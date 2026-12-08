# Before / After Examples

In the "fixed" column, `⁦` and `⁩` are the invisible First-Strong Isolate
characters (U+2066 / U+2069). They are shown here so you can see where wrapping
was applied; in real output they don't display.

## 1. Glued prefixes and scrambled tech terms

- ❌ `الAPI ده بيعمل throttle للrequests عشان الlatency`
- ✅ `الـAPI ده بيعمل throttle للـrequests عشان يقلل الـlatency.`
- Why: definite article attaches with a tatweel (الـAPI); every English noun
  gets the same treatment (للـrequests, الـlatency); sentence ends with an
  Arabic period.

## 2. Price next to Arabic (classic reorder bug)

- ❌ `السعر $5,000, شامل الVAT.`
  (renders visually as: `السعر 5,000$VAT شامل الـ` on some engines)
- ✅ `السعر ⁦$5,000⁩ شامل الـVAT.`
- Why: the price is one LTR island; the comma after it is Arabic `،`.

## 3. Version numbers

- ❌ `حدث التطبيق ل v2.4.1 عشان يصلح الbug`
- ✅ `حدّث التطبيق إلى الإصدار ⁦v2.4.1⁩ عشان يصلح الـbug.`
- Why: version is an isolated LTR run placed after the Arabic noun الإصدار;
  spelling حدّثَ correct; bug keeps الـ prefix.

## 4. Parentheses flipping

- ❌ `الفيتشر (beta) متاح هلأ`
- ✅ `الفيتشر «بيتا» متاح هلأ.` or `الفيتشر ⁦(beta)⁩ متاح هلأ.`
- Why: mixed-language parentheses mirror unpredictably; either translate
  inside «» or isolate the whole parenthetical as one LTR run.

## 5. Percentage at the end of a line

- ❌ `الدقة 99.9% على الtest set`
- ✅ `الدقة ⁦99.9%⁩ على الـtest set.`
- Why: number + % isolated; test set treated as one frozen English unit.

## 6. Half-translated phrase

- ❌ `طلع لنا error في معالجة الأخطاء handling`
- ✅ `طلع لنا ⁦error handling⁩ في الـcheckout.`
- Why: "error handling" is one frozen English unit; never split a technical
  phrase across languages.

## 7. Ping-pong clause switching

- ❌ `We pushed الـupdate بس المستخدمون didn't receive الـnotification`
- ✅ `رفعنا الـupdate، بس المستخدمين ما وصلهم الـnotification.`
- Why: whole sentence re-grammared in the speaker's dialect; English only in
  noun slots.

## 8. Time + unit

- ❌ `الرد بياخد 12 ms بس`
- ✅ `الرد بياخد ⁦12 ms⁩ بس.`
- Why: number and unit isolated together so they never split across a wrap.

## 9. Mixed digits in a date

- ❌ `الاجتماع 7 ديسمبر ٢٠٢٦ الساعة 3 pm`
- ✅ `الاجتماع يوم ٧ ديسمبر ٢٠٢٦، الساعة ⁦3 PM⁩.` (formal MSA)
  or `الاجتماع 7 ديسمبر 2026، الساعة ⁦3 PM⁩.` (tech register)
- Why: pick one digit system and stay consistent; time is an LTR island.

## 10. Question with an English term

- ❌ `هل جربت الـdark mode?` (ASCII ? drifts to the wrong side)
- ✅ `هل جرّبت الـdark mode؟`
- Why: sentence-final punctuation is the Arabic question mark.

## 11. Code inline

- ❌ `شغل npm install وبعدين node server.js`
- ✅ `شغّل ⁦npm install⁩ وبعدين ⁦node server.js⁩.`
- Why: commands are LTR islands; in HTML use `<code>npm install</code>` with
  `dir="ltr"` on the code element instead of isolates.

## 12. Good already — leave it alone

- ✅ `أرسلنا الـinvoice للعميل، وقال بيرجع لنا بكرة.`
- Lesson: not every English word needs wrapping. Plain words fully surrounded
  by Arabic letters with no adjacent punctuation or digits render stably.

## Mini style guide decisions (pick per project, then be consistent)

| Decision | Option A | Option B |
|---|---|---|
| Digits | Western 0-9 (tech) | Eastern ٠-٩ (literary/formal) |
| "Cancel" | إلغاء (MSA) | كنسل (Gulf casual UI) |
| "Settings" | الإعدادات | الـsettings (only if audience says it) |
| Quotation | «» Arabic | "" inside English runs |
| Emoji | none (docs) | 1 at visual end (social) |
