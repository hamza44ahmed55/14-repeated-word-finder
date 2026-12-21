/* The counting engine the page runs, written to match wordrepeat/ in Python.
   A hash map keyed by the folded word: fold first, then look up, because a key
   that can still change its spelling splits one word into three. */

export const MARKS = /[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]/g;

const LETTERS = {
  "\u0623": "\u0627", "\u0625": "\u0627", "\u0622": "\u0627", "\u0671": "\u0627",
  "\u0649": "\u064a", "\u0626": "\u064a", "\u0624": "\u0648", "\u0629": "\u0647",
};

const DIGITS = {
  "\u0660": "0", "\u0661": "1", "\u0662": "2", "\u0663": "3", "\u0664": "4",
  "\u0665": "5", "\u0666": "6", "\u0667": "7", "\u0668": "8", "\u0669": "9",
  "\u06f0": "0", "\u06f1": "1", "\u06f2": "2", "\u06f3": "3", "\u06f4": "4",
  "\u06f5": "5", "\u06f6": "6", "\u06f7": "7", "\u06f8": "8", "\u06f9": "9",
};

// JavaScript's \w is ASCII only, so Arabic letters need Unicode property escapes.
// Marks (\p{M}) stay inside the word: they are dropped by fold(), not by the
// tokenizer, so a voweled word is still one word.
export const WORD = /[\p{L}\p{M}]+(?:['\u2019\-][\p{L}\p{M}]+)*|\p{N}+/gu;

export function fold(text) {
  return String(text)
    .replace(MARKS, "")
    .replace(/[\u0623\u0625\u0622\u0671\u0649\u0626\u0624\u0629]/g, (ch) => LETTERS[ch])
    .replace(/[\u0660-\u0669\u06f0-\u06f9]/g, (ch) => DIGITS[ch])
    .toLowerCase();
}

/* Arabic writes "the coffee" as القهوة and "and the coffee" as والقهوة, so the
   article and the one-letter word in front of it come off before the lookup.
   Conservative on purpose: only when three letters or more are left. */
const ONE_LETTER_PREFIXES = "\u0648\u0641\u0628\u0643\u0644";

export function stripPrefix(word) {
  if (word.length > 4 && word.startsWith("\u0627\u0644")) return word.slice(2);
  if (word.length > 5 && ONE_LETTER_PREFIXES.includes(word[0]) && word.slice(1).startsWith("\u0627\u0644")) return word.slice(3);
  if (word.length > 5 && word.startsWith("\u0644\u0644")) return word.slice(2);
  return word;
}

export function foldWord(word) {
  return stripPrefix(fold(word));
}

export function tokensInLine(line, lineNumber) {
  const found = [];
  WORD.lastIndex = 0;
  let match;
  while ((match = WORD.exec(line)) !== null) {
    found.push({ text: match[0], key: foldWord(match[0]), line: lineNumber, column: match.index + 1 });
  }
  return found;
}

export const ENGLISH_STOPWORDS = ("a an the and or but if then than that this these those there here of in on at to " +
  "for from by with without as is are was were be been being am do does did done have has had having it its i you he " +
  "she we they them him her us my your his their our not no so such can could would should will shall may might must " +
  "just about into over under again very too also only more most some any each every").split(" ");

export const ARABIC_STOPWORDS = ("في من على الى إلى عن مع هذا هذه ذلك تلك التي الذي الذين كان كانت يكون تكون هو هي هم هن " +
  "انا أنا انت أنت ان أن إن لا لم لن ما ماذا كيف متى اين أين كل بعض غير بين قد لقد ثم او أو و ف ب ل ك كما لكن بل حتى " +
  "إذا اذا عليه عليها فيه فيها منه منها له لها به بها هناك هنا ايضا أيضا نحن انتم أنتم عند لدى").split(" ");

export class Counter {
  constructor({ stopwords = [], minLength = 1, minCount = 2, top = 8 } = {}) {
    this.stopwords = new Set(stopwords.map((w) => foldWord(w)).filter(Boolean));
    this.minLength = Math.max(1, minLength);
    this.minCount = Math.max(2, minCount);
    this.top = top;
    this.words = new Map();
    this.seen = 0;
    this.counted = 0;
    this.skippedStop = 0;
    this.skippedShort = 0;
  }

  feedLine(line, lineNumber) {
    for (const token of tokensInLine(line, lineNumber)) this.feedToken(token);
  }

  feedToken(token) {
    this.seen += 1;
    const key = token.key;
    if (!key) return;
    if (this.stopwords.has(key)) { this.skippedStop += 1; return; }
    if (key.length < this.minLength) { this.skippedShort += 1; return; }
    this.counted += 1;
    let found = this.words.get(key);
    if (!found) {
      found = { key, shown: token.text, count: 0, firstLine: token.line, firstColumn: token.column, lines: [] };
      this.words.set(key, found);
    }
    found.count += 1;
    if (found.lines[found.lines.length - 1] !== token.line) found.lines.push(token.line);
  }

  feed(text) {
    text.split("\n").forEach((line, index) => this.feedLine(line, index + 1));
  }

  repeats() {
    const found = [...this.words.values()].filter((o) => o.count >= this.minCount);
    found.sort((a, b) => b.count - a.count || a.firstLine - b.firstLine || a.firstColumn - b.firstColumn);
    return found.slice(0, this.top);
  }

  perThousand(occurrence) {
    return this.counted === 0 ? 0 : (occurrence.count * 1000) / this.counted;
  }
}

export class PhraseCounter {
  constructor({ size = 3, minCount = 2, top = 3 } = {}) {
    if (size < 2) throw new Error("a phrase needs at least two words");
    this.size = size;
    this.minCount = Math.max(2, minCount);
    this.top = top;
    this.phrases = new Map();
    this.window = [];
  }

  feedLine(line, lineNumber) {
    // A phrase is a run of words on one line: a line break ends it.
    this.window = [];
    for (const token of tokensInLine(line, lineNumber)) {
      if (!token.key) { this.window = []; continue; }
      this.window.push(token);
      if (this.window.length > this.size) this.window.shift();
      if (this.window.length === this.size) {
        const key = this.window.map((t) => t.key).join(" ");
        let found = this.phrases.get(key);
        if (!found) {
          found = {
            key,
            shown: this.window.map((t) => t.text).join(" "),
            count: 0,
            firstLine: this.window[0].line,
            lines: [],
          };
          this.phrases.set(key, found);
        }
        found.count += 1;
        const last = this.window[this.window.length - 1].line;
        if (found.lines[found.lines.length - 1] !== last) found.lines.push(last);
      }
    }
  }

  feed(text) {
    text.split("\n").forEach((line, index) => this.feedLine(line, index + 1));
  }

  repeats() {
    const found = [...this.phrases.values()].filter((o) => o.count >= this.minCount);
    found.sort((a, b) => b.count - a.count || a.firstLine - b.firstLine);
    return found.slice(0, this.top);
  }
}

export function countText(text, options = {}) {
  const counter = new Counter(options);
  counter.feed(text);
  return counter;
}
