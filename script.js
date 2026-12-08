"use strict";

// Mizaj — browser tools for mixed Arabic/English writing.
// No dependencies. All processing happens locally in this page.

const LRI = "\u2066";
const PDI = "\u2069";
const LRM = "\u200e";
const $ = (selector) => document.querySelector(selector);

const systemRules = `You write Arabic for bilingual Arabic/English readers. Sentences are grammatically Arabic (right-to-left) with English technical terms, brands, and code as inline left-to-right units — never transliterated, never glued to Arabic letters without a tatweel (ـ).

RULES
1. Keep English only for: technical terms without a settled Arabic equivalent, brand/product names, code/commands/identifiers, and industry titles the audience actually uses. Translate everything else into natural Arabic.If a common Arabic word exists, use it: Desktop → سطح المكتب، Drivers → التعريفات، Settings → الإعدادات، File → ملف..
2. Sentence grammar is 100% Arabic. English fills noun slots only. Attach الـ to an English word with a tatweel (ـ, U+0640), with no space and no hyphen: الـAPI، للـrequests. Pronouns never attach to English words; use a separate word: الـtoken بتاعك (Egyptian), الـtoken تبعتك (Levantine), الـtoken الخاص بك (MSA). Never write transliterations of tech terms like ديبلوي or كاش, and never glued or hyphenated forms like والAPI or ال-API.
3. Variety: {{VARIETY}}. Register: {{REGISTER}}. Register meanings: formal = written MSA style, no slang; neutral = polite everyday language with light dialect; casual = spoken dialect, like a chat message to a teammate. Stay consistent; do not mix dialects.
4. BiDi safety for channel = {{CHANNEL}}:
   - plain-text: wrap in U+2066…U+2069 (⁦…⁩) every English run that contains or touches a digit, slash, dot, or other punctuation. A name with a number, an ID, or a path is one run: ⁦Raspberry Pi 5⁩، ⁦PID 1⁩، ⁦/dev/video0⁩. Versions, prices, percentages, and number+unit pairs are single wrapped runs too: ⁦v2.4.1⁩، ⁦$5,000⁩، ⁦99.9%⁩، ⁦12 ms⁩.
   - HTML: wrap those runs in <span dir="ltr">…</span> instead. Inline code uses <code dir="ltr">…</code>.
   - Markdown (chat apps such as ChatGPT or Claude): raw HTML does not render there, so never output <span> or <code> tags. Use the ⁦…⁩ wrappers from the plain-text rule. Put commands and paths in inline code and wrap the whole code span: ⁦\`/dev/video0\`⁩.
   - Use Arabic clause punctuation ، ؛ ؟ outside English runs; ASCII , . ? only inside them. Keep parentheticals in one language.
5. Typography: no decorative tashkeel; correct ة/ه, ى/ي, and hamza; English keeps original casing (API, iOS, OAuth). Digits: {{DIGITS}}.
6. Before answering, silently check: Arabic grammar end-to-end; no lazy untranslated words; all risky English runs wrapped; punctuation on the correct side.

If the user writes in Arabic, reply in the same variety they use.`;

const examples = [
  {
    title: "Price and VAT",
    bad: "السعر $5,000, شامل الVAT.",
    good: "السعر ⁦$5,000⁩ شامل الـVAT.",
    note: "Price isolated as one LTR run; الـ attached with a tatweel."
  },
  {
    title: "Commands in a sentence",
    bad: "شغل npm install وبعدين node server.js",
    good: "شغّل ⁦npm install⁩ وبعدين ⁦node server.js⁩.",
    note: "Each command is protected from RTL reordering."
  },
  {
    title: "Percentage and test set",
    bad: "الدقة 99.9% على الtest set",
    good: "الدقة ⁦99.9%⁩ على الـtest set.",
    note: "Number + % isolated; test set treated as one frozen unit."
  },
  {
    title: "Version number",
    bad: "حدث التطبيق ل v2.4.1 عشان يصلح الbug",
    good: "حدّث التطبيق إلى الإصدار ⁦v2.4.1⁩ عشان يصلح الـbug.",
    note: "Version placed after an Arabic noun and wrapped."
  },
  {
    title: "Half-translated phrase",
    bad: "طلع لنا error في معالجة الأخطاء handling",
    good: "طلع لنا ⁦error handling⁩ في الـcheckout.",
    note: "A technical phrase stays together in one language."
  },
  {
    title: "Question punctuation",
    bad: "هل جربت الـdark mode?",
    good: "هل جرّبت الـdark mode؟",
    note: "The Arabic question mark ends the Arabic sentence."
  }
];

function fields() {
  return {
    task: $("#task").value.trim(),
    audience: $("#audience").value.trim() || "general bilingual readers",
    variety: $("#variety").value,
    register: $("#register").value,
    channel: $("#channel").value,
    digits: $("#digits").value,
    length: $("#length").value.trim() || "as long as the task needs",
    terms: $("#terms").value.trim() || "choose only the terms that genuinely need English"
  };
}

function buildPrompts() {
  const f = fields();
  const system = systemRules
    .replaceAll("{{VARIETY}}", f.variety)
    .replaceAll("{{REGISTER}}", f.register)
    .replaceAll("{{CHANNEL}}", f.channel)
    .replaceAll("{{DIGITS}}", f.digits);

  const task = `Using the mixed-writing rules in the system prompt, complete this task:

TASK: ${f.task}
AUDIENCE: ${f.audience}
VARIETY / REGISTER: ${f.variety} / ${f.register}
CHANNEL: ${f.channel}
LENGTH: ${f.length}
MUST-KEEP ENGLISH TERMS: ${f.terms}

Work in four passes:
1. Draft the sentence(s) in Arabic with ⟦ ⟧ slots for English terms.
2. Fill each slot with one English unit, attaching الـ with a tatweel (ـ) when needed.
3. Run the language pass and the BiDi direction pass for the selected channel.
4. Compare A and B: every English term in A must be in B, and every term in B must be in A. Fix A or B until they match.

Return only:
A. The final copy, ready to paste.
B. One line that lists the English terms in A, copied exactly as written in A. Do not add any other claims to B.`;

  $("#system-output").value = system;
  $("#task-output").value = task;
}

async function copyText(text, successMessage) {
  if (!text) {
    toast("There is nothing to copy yet.");
    return;
  }
  try {
    await navigator.clipboard.writeText(text);
    toast(successMessage || "Copied to clipboard.");
  } catch (_) {
    const helper = document.createElement("textarea");
    helper.value = text;
    helper.setAttribute("readonly", "");
    helper.style.position = "fixed";
    helper.style.opacity = "0";
    document.body.appendChild(helper);
    helper.select();
    const copied = document.execCommand("copy");
    helper.remove();
    toast(copied ? (successMessage || "Copied to clipboard.") : "Copy failed — select the text and copy manually.");
  }
}

let toastTimer;
function toast(message) {
  const el = $("#toast");
  el.textContent = message;
  el.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("visible"), 2600);
}

// ----- BiDi fixer -----
// Matches Latin-led runs and tech punctuation, stopping before Arabic letters.
// Digits include ASCII, Arabic-Indic (U+0660-0669) and Extended Arabic-Indic
// (U+06F0-06F9). A digit-group separator (",", U+060C, U+066B, U+066C) joins
// the run only between two digits: "$5,000" stays whole, "$5, then" does not.
const DIGIT = "0-9\\u0660-\\u0669\\u06F0-\\u06F9";
const RUN_START = `[\\$A-Za-z${DIGIT}(/]`;
const RUN_BODY = `(?:[A-Za-z${DIGIT}_.'’+#/&%@():\\-]|(?<=[${DIGIT}])[,\\u060C\\u066B\\u066C](?=[${DIGIT}]))*`;
const RUN = new RegExp(`${RUN_START}${RUN_BODY}(?:[ \\t]+${RUN_START}${RUN_BODY})*`, "g");
const PROTECTED = /(\u2066[\s\S]*?\u2069)|(<span\b[^>]*\bdir=["']?ltr["']?[^>]*>[\s\S]*?<\/span>)|(```[\s\S]*?```)/gi;
const TAG = /(<[^>]+>)/g;
const TRAILING = ".,;:!?،؛";

function trimRun(raw) {
  let start = 0;
  let end = raw.length;
  while (end > 0 && TRAILING.includes(raw[end - 1])) end--;
  while (start < end && TRAILING.includes(raw[start])) start++;
  return { run: raw.slice(start, end), leading: raw.slice(0, start), trailing: raw.slice(end) };
}

function worthWrapping(run) {
  if (/[A-Za-z]/.test(run)) return true;
  if (run.startsWith("$") || /[%$.,/:#+&@_-]/.test(run)) return true;
  return false;
}

function escapeHtml(value) {
  return value.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

function wrapRun(run, mode) {
  if (mode === "html") return `<span dir="ltr">${escapeHtml(run)}</span>`;
  if (mode === "lrm") return `${LRM}${run}${LRM}`;
  return `${LRI}${run}${PDI}`;
}

function processPlain(text, mode, skipTags) {
  let count = 0;
  const replace = (raw) => {
    const parts = trimRun(raw);
    if (!parts.run || !worthWrapping(parts.run)) return raw;
    count++;
    return parts.leading + wrapRun(parts.run, mode) + parts.trailing;
  };

  let output;
  if (skipTags) {
    const chunks = text.split(TAG);
    for (let i = 0; i < chunks.length; i += 2) chunks[i] = chunks[i].replace(RUN, replace);
    output = chunks.join("");
  } else {
    output = text.replace(RUN, replace);
  }
  return { output, count };
}

function wrapBidi(text, mode) {
  if (mode === "strip") return { output: stripMarks(text), count: 0 };
  let output = "";
  let position = 0;
  let count = 0;
  PROTECTED.lastIndex = 0;
  let match;
  while ((match = PROTECTED.exec(text)) !== null) {
    const before = processPlain(text.slice(position, match.index), mode, mode === "html");
    output += before.output + match[0];
    count += before.count;
    position = match.index + match[0].length;
  }
  const rest = processPlain(text.slice(position), mode, mode === "html");
  output += rest.output;
  count += rest.count;
  return { output, count };
}

function stripMarks(text) {
  return text.replace(/[\u2066\u2069\u200e\u200f]/g, "");
}

function checkBidi(text) {
  const issues = [];
  const lines = text.split("\n");
  lines.forEach((line, index) => {
    const protectedRanges = [];
    PROTECTED.lastIndex = 0;
    let match;
    while ((match = PROTECTED.exec(line)) !== null) {
      protectedRanges.push([match.index, match.index + match[0].length]);
    }
    RUN.lastIndex = 0;
    while ((match = RUN.exec(line)) !== null) {
      if (protectedRanges.some(([a, b]) => match.index >= a && match.index < b)) continue;
      const { run } = trimRun(match[0]);
      if (!run || !worthWrapping(run)) continue;
      const before = match.index > 0 ? line[match.index - 1] : "";
      const after = match.index + match[0].length < line.length ? line[match.index + match[0].length] : "";
      if (/[%$.,/:#\-()0-9]/.test(before + run + after)) {
        issues.push(`Line ${index + 1}: “${run}” touches punctuation or digits and needs a direction wrapper.`);
      }
      const following = line.slice(match.index + match[0].length, match.index + match[0].length + 3);
      if (/^[.,!?]\s?[\u0600-\u06FF]/.test(following)) {
        issues.push(`Line ${index + 1}: use Arabic ، ؛ ؟ after the English run instead of ASCII punctuation.`);
      }
    }
  });
  return issues;
}

function runFixer(checkOnly) {
  const input = $("#bidi-input").value;
  const status = $("#fix-status");
  status.className = "form-note";

  if (!input.trim()) {
    status.textContent = "Paste or write some mixed Arabic–English text first.";
    status.classList.add("error");
    $("#bidi-input").focus();
    return;
  }

  if (checkOnly) {
    const issues = checkBidi(input);
    $("#bidi-output").value = issues.length ? issues.map((issue) => `• ${issue}`).join("\n") : "✓ No unprotected risky runs found.";
    renderPreview(input);
    status.textContent = issues.length ? `${issues.length} potential issue${issues.length === 1 ? "" : "s"} found.` : "Looks clean. Still test in the real destination.";
    status.classList.add(issues.length ? "error" : "success");
    return;
  }

  const mode = $("#wrap-mode").value;
  const result = wrapBidi(input, mode);
  $("#bidi-output").value = result.output;
  renderPreview(result.output);
  status.textContent = mode === "strip" ? "Direction marks removed." : `Done — ${result.count} English run${result.count === 1 ? "" : "s"} wrapped.`;
  status.classList.add("success");
}

function renderPreview(value) {
  const preview = $("#bidi-preview");
  if (!value.trim()) {
    preview.innerHTML = '<span class="muted">The rendered preview will appear here.</span>';
    return;
  }
  // Only the selected wrapper markup is interpreted; all other text is escaped.
  const escaped = escapeHtml(value)
    .replaceAll("&lt;span dir=&quot;ltr&quot;&gt;", '<span dir="ltr">')
    .replaceAll("&lt;/span&gt;", "</span>")
    .replaceAll("&lt;code dir=&quot;ltr&quot;&gt;", '<code dir="ltr">')
    .replaceAll("&lt;/code&gt;", "</code>");
  preview.innerHTML = escaped;
}

function renderExamples() {
  $("#example-grid").innerHTML = examples.map((example, index) => `
    <article class="example-card">
      <h3>${escapeHtml(example.title)}</h3>
      <div class="example-line bad" dir="rtl" lang="ar">
        <span class="example-label">BEFORE</span><p>${escapeHtml(example.bad)}</p>
      </div>
      <div class="example-line good" dir="rtl" lang="ar">
        <span class="example-label good">AFTER</span><p>${escapeHtml(example.good)}</p>
      </div>
      <p class="form-note">${escapeHtml(example.note)}</p>
      <div class="example-actions">
        <button class="text-button" type="button" data-example-copy="${index}">Copy fixed example</button>
        <button class="text-button" type="button" data-example-test="${index}">Test in fixer ↑</button>
      </div>
    </article>`).join("");
}

// ----- Presets and downloads -----
function setPresetStatus(message, isError) {
  const status = $("#preset-status");
  status.textContent = message;
  status.style.color = isError ? "var(--danger)" : "";
}

async function savePreset() {
  const preset = fields();
  setPresetStatus("Saving…", false);
  try {
    if (window.mizaj && mizaj.db) {
      await mizaj.db.set("mizaj-preset", preset);
      setPresetStatus("Preset saved for your next visit.", false);
    } else {
      localStorage.setItem("mizaj-preset", JSON.stringify(preset));
      setPresetStatus("Preset saved in this browser.", false);
    }
  } catch (_) {
    setPresetStatus("Could not save the preset. Browser storage may be unavailable.", true);
  }
}

async function loadPreset(announce = true) {
  if (announce) setPresetStatus("Loading…", false);
  try {
    let preset = null;
    if (window.mizaj && mizaj.db) {
      preset = await mizaj.db.get("mizaj-preset");
    } else {
      const saved = localStorage.getItem("mizaj-preset");
      preset = saved ? JSON.parse(saved) : null;
    }
    if (!preset) {
      if (announce) setPresetStatus("No saved preset found yet.", true);
      return;
    }
    Object.entries(preset).forEach(([key, value]) => {
      const el = $("#" + key);
      if (el && typeof value === "string") el.value = value;
    });
    buildPrompts();
    setPresetStatus("Saved preset restored.", false);
  } catch (_) {
    if (announce) setPresetStatus("Could not load the saved preset.", true);
  }
}

function downloadPrompts() {
  buildPrompts();
  const content = `# Mixed Arabic–English prompt kit\n\nGenerated by Mizaj. Keep both prompts together when using them.\n\n## System prompt\n\n\`\`\`text\n${$("#system-output").value}\n\`\`\`\n\n## Task prompt\n\n\`\`\`text\n${$("#task-output").value}\n\`\`\`\n`;
  const url = URL.createObjectURL(new Blob([content], { type: "text/markdown;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "mizaj-prompts.md";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  toast("Prompt kit downloaded.");
}

function bindEvents() {
  $("#brief-form").addEventListener("submit", (event) => {
    event.preventDefault();
    buildPrompts();
    toast("Prompts generated.");
  });
  $("#save-preset").addEventListener("click", savePreset);
  $("#load-preset").addEventListener("click", () => loadPreset(true));
  $("#download-prompts").addEventListener("click", downloadPrompts);
  $("#fix-text").addEventListener("click", () => runFixer(false));
  $("#check-text").addEventListener("click", () => runFixer(true));
  $("#wrap-mode").addEventListener("change", () => {
    if ($("#bidi-output").value) runFixer(false);
  });
  $("#load-sample").addEventListener("click", () => {
    $("#bidi-input").value = "السعر $5,000, شامل الVAT.\nشغل npm install وبعدين node server.js\nالدقة 99.9% على الـtest set.";
    runFixer(false);
  });

  document.querySelectorAll("[data-copy]").forEach((button) => {
    button.addEventListener("click", () => {
      const target = $("#" + button.dataset.copy);
      const label = button.closest(".card-title-row")?.querySelector("h3")?.textContent || "Text";
      copyText(target.value, `${label} copied.`);
    });
  });

  $("#example-grid").addEventListener("click", (event) => {
    const copyButton = event.target.closest("[data-example-copy]");
    const testButton = event.target.closest("[data-example-test]");
    if (copyButton) copyText(examples[Number(copyButton.dataset.exampleCopy)].good, "Fixed example copied.");
    if (testButton) {
      $("#bidi-input").value = examples[Number(testButton.dataset.exampleTest)].bad;
      runFixer(false);
      $("#fixer").scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });
}

buildPrompts();
renderExamples();
renderPreview("");
bindEvents();
loadPreset(false);
