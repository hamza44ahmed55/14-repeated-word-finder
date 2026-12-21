import { Counter, PhraseCounter, tokensInLine, ENGLISH_STOPWORDS, ARABIC_STOPWORDS, foldWord } from "./repeat.js";

/* Both pieces of writing are invented for this page. They are here so the count
   has something to count; no file is read and nothing is sent anywhere. */

const TEXTS = {
  ar: [
    "المقهى الصغير في حي الصداقة فتح أبوابه الأسبوع اللي فات، وأحمد صاحبه بيقول إنه",
    "بيقدّم القهوة البلدية على الطريقة القديمة. القهوة هنا مش مشروب بس، القهوة عند",
    "أحمد حكاية. زباين الحي بيجو كل صباح، والقهوة بتتحضّر على الرمل قدامهم.",
    "احمد كمان بيبيع التمر والحلبة، وبيقعد مع الزباين يحكي لهم عن القهوة وأصلها.",
    "الأسعار بسيطة، والقهوة غالية عند ناس كتير لكن هنا القهوة في متناول الجميع.",
    "المقهى بيستقبل الزباين من الصبح لحد المغرب، والحكاية نفسها بتتكرر كل يوم:",
    "حد يدخل، يطلب القهوة، يقعد، ويسمع حكاية أحمد عن القهوة.",
  ].join("\n"),
  en: [
    "The bus route that runs past the market was changed on Monday, and the quiet",
    "street behind the school is quiet no longer. The route now turns before the",
    "bakery, which means the route skips the two stops the drivers used to keep.",
    "Riders on the quiet street waited twenty minutes for a bus that no longer",
    "comes that way. The company says the route will be reviewed again in spring,",
    "and that the quiet street will keep at least one stop when the route changes.",
  ].join("\n"),
};

const COPY = {
  ar: {
    lang: "ar",
    toggle: "EN",
    toggleLabel: "English",
    title: "الكلمة اللي بتتكرر",
    subtitle: "نص مكتوب، والكلمة اللي رجعت كتير مش باينة لحد ما تتعدّ.",
    sample: "النص",
    repeats: "اللي بيتكرر",
    phrases: "كلمتين بيتكرروا مع بعض",
    why: "ليه العد محتاج خريطة",
    stats: (seen, counted, skipped) => `${seen} كلمة في النص، ${counted} منهم اتعدّوا، ${skipped} كلمات ربط اتخطّت.`,
    empty: "مفيش كلمة اتكررت في النص ده.",
    times: "مرة",
    timesFor: (n) => (n === 1 ? "مرة" : n === 2 ? "مرتين" : n <= 10 ? "مرات" : "مرة"),
    perThousand: "لكل ألف كلمة",
    firstLine: "أول مرة في سطر",
    phraseTimes: "مرة",
    badge: "المشروع 14 من 100",
    notes: [
      ["الطي قبل العد", "أحمد واحمد، وعلى وعلي، والحركات اللي بتتكتب للشكل: كلهم بيتحولوا لشكل واحد قبل ما يبقوا مفتاح في الخريطة، وإلا الكلمة الواحدة تتحسب كأنها ثلاث كلمات."],
      ["كلمات الربط مش بتتحسب", "زي «في» و«من» و«⁦the⁩» و«⁦of⁩»: موجودة في أي نص، فظهورها مش عادة كاتب."],
      ["الترتيب ثابت", "لو كلمتين ليهم نفس العدد، اللي ظهر الأول بييجي الأول: الخريطة نفسها ملهاش ترتيب."],
      ["الجملة مفتاحها ثابت", "الجملة اللي بتتكرر بتتخزن كسلسلة كلمات مش بتتغير، لأن الخريطة بتلاقي المفتاح بالهاش بتاعه، والهاش لازم يفضل زي ما هو طول ما المفتاح جوه الخريطة."],
    ],
  },
  en: {
    lang: "en",
    toggle: "العربية",
    toggleLabel: "Arabic",
    title: "The word you keep using",
    subtitle: "A finished piece of writing, and the word that keeps coming back, invisible until you count it.",
    sample: "The text",
    repeats: "What repeats",
    phrases: "Phrases that repeat",
    why: "Why the count needs a map",
    stats: (seen, counted, skipped) => `${seen} words in the text, ${counted} counted, ${skipped} function words skipped.`,
    empty: "No word repeats in this text.",
    times: "times",
    timesFor: (n) => (n === 1 ? "time" : "times"),
    perThousand: "per 1000 words",
    firstLine: "first on line",
    phraseTimes: "times",
    badge: "Project 14 of 100",
    notes: [
      ["Fold before counting", "Two spellings of the same name, two spellings of the same preposition, the short vowels written for shape: each is folded to one spelling before it becomes a key, or one word counts as three."],
      ["Function words are skipped", "words like the, of, and their Arabic equivalents: they are frequent in any text, so their presence says nothing about the writer."],
      ["The order is fixed", "when two words have the same count, the one seen first comes first: the map itself has no order."],
      ["A phrase key never changes", "a repeated phrase is stored as a tuple of words, because a map finds a key by its hash and that hash has to stay the same while the key is in the map."],
    ],
  },
};

const $ = (id) => document.getElementById(id);
let lang = location.hash === "#en" ? "en" : "ar";
let openKey = null;

function escapeHtml(text) {
  return text.replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
}

function highlight(line, lineNumber, keys) {
  const tokens = tokensInLine(line, lineNumber);
  let out = "";
  let at = 0;
  for (const token of tokens) {
    if (!keys.has(token.key)) continue;
    const start = token.column - 1;
    out += escapeHtml(line.slice(at, start));
    out += `<mark>${escapeHtml(line.slice(start, start + token.text.length))}</mark>`;
    at = start + token.text.length;
  }
  return out + escapeHtml(line.slice(at));
}

function countLabel(copy, n) {
  if (copy.lang === "ar" && n === 2) return "مرتين";
  return `<span class="num">${n}</span> ${copy.timesFor(n)}`;
}

function formatNumber(value) {
  const text = value.toFixed(1);
  return text.endsWith(".0") ? text.slice(0, -2) : text;
}

function render() {
  const copy = COPY[lang];
  const text = TEXTS[lang];
  const stopwords = [...ENGLISH_STOPWORDS, ...ARABIC_STOPWORDS];
  const counter = new Counter({ stopwords, minLength: 1, minCount: 2, top: 8 });
  counter.feed(text);
  const repeats = counter.repeats();
  const lines = text.split("\n");

  document.documentElement.lang = copy.lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  document.title = lang === "ar" ? "الكلمة اللي بتتكرر · The word you keep using" : "The word you keep using · الكلمة اللي بتتكرر";
  $("title").textContent = copy.title;
  $("subtitle").textContent = copy.subtitle;
  $("sample-heading").textContent = copy.sample;
  $("repeats-heading").textContent = copy.repeats;
  $("phrases-heading").textContent = copy.phrases;
  $("why-heading").textContent = copy.why;
  $("badge").textContent = copy.badge;
  $("lang").textContent = copy.toggle;
  $("lang").setAttribute("aria-label", copy.toggleLabel);
  $("stats").innerHTML = `<b class="num">${counter.seen}</b> ${escapeHtml(copy.stats("", counter.counted, counter.skippedStop)).trim()}`;

  const topKey = repeats.length ? repeats[0].key : null;
  const keys = new Set(repeats.map((o) => o.key));
  $("sample").innerHTML = lines
    .map((line, index) => (topKey && keys.has(topKey) ? highlight(line, index + 1, keys) : escapeHtml(line)))
    .join("\n");

  const list = $("repeats");
  list.innerHTML = "";
  $("empty").hidden = repeats.length > 0;
  $("empty").textContent = copy.empty;
  const most = repeats.length ? repeats[0].count : 1;

  for (const [index, found] of repeats.entries()) {
    const expanded = openKey === found.key;
    const row = document.createElement("button");
    row.type = "button";
    row.className = "row";
    row.setAttribute("aria-expanded", expanded ? "true" : "false");
    row.dataset.key = found.key;
    row.innerHTML = `
      <span class="rank num">${index + 1}</span>
      <span><span class="word">${escapeHtml(found.shown)}</span>
        <span class="meter"><span style="width:${Math.max(6, Math.round((found.count / most) * 100))}%"></span></span></span>
      <span class="count">${countLabel(copy, found.count)}</span>`;
    const where = document.createElement("div");
    where.className = "where";
    where.innerHTML = `<ul>${found.lines
      .map((lineNumber) => {
        const line = lines[lineNumber - 1] || "";
        return `<li><span class="line-no num">${lineNumber}</span> · ${highlight(line, lineNumber, new Set([found.key]))}</li>`;
      })
      .join("")}</ul>
      <p class="stats"><span class="num">${formatNumber(counter.perThousand(found))}</span> ${escapeHtml(copy.perThousand)} · ${escapeHtml(copy.firstLine)} <span class="num">${found.firstLine}</span></p>`;
    row.addEventListener("click", () => {
      openKey = openKey === found.key ? null : found.key;
      render();
      const again = document.querySelector(`.row[data-key="${CSS.escape(found.key)}"]`);
      if (again) again.focus();
    });
    list.append(row, where);
  }

  const phraseCounter = new PhraseCounter({ size: 2, minCount: 2, top: 3 });
  phraseCounter.feed(text);
  const phrases = phraseCounter.repeats();
  const phraseBox = $("phrases");
  phraseBox.innerHTML = phrases.length
    ? phrases
        .map(
          (found) =>
            `<p class="phrase"><b>${escapeHtml(found.shown)}</b> · ${countLabel(copy, found.count)} · ${escapeHtml(copy.firstLine)} <span class="num">${found.firstLine}</span></p>`
        )
        .join("")
    : `<p class="stats">${escapeHtml(copy.empty)}</p>`;

  const notes = $("notes");
  notes.innerHTML = copy.notes.map(([head, body]) => `<li><b>${escapeHtml(head)}.</b> ${escapeHtml(body)}</li>`).join("");
}

$("lang").addEventListener("click", () => {
  lang = lang === "ar" ? "en" : "ar";
  openKey = null;
  render();
  $("lang").focus();
});

render();
