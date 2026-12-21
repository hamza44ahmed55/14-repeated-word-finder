/* The page's copy of the counter has to follow the same rules as the Python
   package: same folding, same tokens, same order, same phrase keys. */

import assert from "node:assert/strict";
import { Counter, PhraseCounter, fold, foldWord, tokensInLine, ENGLISH_STOPWORDS, ARABIC_STOPWORDS } from "../docs/repeat.js";

let passed = 0;
function check(name, fn) {
  try {
    fn();
    passed += 1;
  } catch (error) {
    console.error(`FAIL ${name}: ${error.message}`);
    process.exitCode = 1;
  }
}

check("alef forms fold to one letter", () => {
  for (const word of ["أحمد", "إحمد", "آحمد", "ٱحمد"]) assert.equal(foldWord(word), "احمد");
});

check("alef maqsura and yeh are one word", () => {
  assert.equal(foldWord("على"), foldWord("علي"));
});

check("teh marbuta and heh are one word", () => {
  assert.equal(foldWord("مدرسة"), foldWord("مدرسه"));
});

check("short vowels are dropped", () => {
  assert.equal(foldWord("مَدْرَسَة"), foldWord("مدرسة"));
});

check("tatweel is dropped", () => {
  assert.equal(foldWord("كتـــاب"), "كتاب");
});

check("english is lowercased", () => {
  assert.equal(foldWord("Folder"), "folder");
});

check("arabic digits become ascii", () => {
  assert.equal(foldWord("٣٤٥"), "345");
  assert.equal(foldWord("۳۴۵"), "345");
});

check("the article comes off", () => {
  assert.equal(foldWord("القهوة"), foldWord("قهوة"));
});

check("a prefix in front of the article comes off", () => {
  for (const word of ["والقهوة", "بالقهوة", "فالقهوة", "كالقهوة", "للقهوة"]) assert.equal(foldWord(word), "قهوه", word);
});

check("a word that only looks like the article is left alone", () => {
  assert.equal(foldWord("كلب"), "كلب");
  assert.equal(foldWord("الله"), "الله");
});

check("folding twice changes nothing", () => {
  const once = foldWord("الأَسْئِلَة");
  assert.equal(foldWord(once), once);
});

check("folding keeps spaces and punctuation", () => {
  assert.equal(fold("أحمد، على."), "احمد، علي.");
});

check("arabic words are tokens", () => {
  assert.deepEqual(tokensInLine("كتب أحمد هنا", 1).map((t) => t.text), ["كتب", "أحمد", "هنا"]);
});

check("columns are counted from one", () => {
  assert.deepEqual(tokensInLine("كتب أحمد", 1).map((t) => t.column), [1, 5]);
});

check("a voweled word is one token", () => {
  assert.deepEqual(tokensInLine("مَدْرَسَة جديدة", 1).map((t) => t.text), ["مَدْرَسَة", "جديدة"]);
});

check("apostrophes and hyphens keep a word whole", () => {
  assert.deepEqual(tokensInLine("don't re-read it", 1).map((t) => t.text), ["don't", "re-read", "it"]);
});

check("digits are tokens", () => {
  assert.deepEqual(tokensInLine("line 12 of 340", 1).map((t) => t.key), ["line", "12", "of", "340"]);
});

check("punctuation is not a word", () => {
  assert.deepEqual(tokensInLine("— ؟ !", 1), []);
});

check("a word used once is not a repeat", () => {
  const counter = new Counter({ stopwords: [] });
  counter.feed("alpha beta gamma");
  assert.deepEqual(counter.repeats(), []);
});

check("counts and lines are recorded", () => {
  const counter = new Counter({ stopwords: [] });
  counter.feed("walk on\nwalk back");
  const found = counter.repeats()[0];
  assert.equal(found.count, 2);
  assert.deepEqual(found.lines, [1, 2]);
});

check("stopwords are folded before comparing", () => {
  const counter = new Counter({ stopwords: ["أنا"] });
  counter.feed("انا هنا انا هنا");
  assert.equal(counter.skippedStop, 2);
  assert.deepEqual(counter.repeats().map((o) => o.key), ["هنا"]);
});

check("ties keep the order of first appearance", () => {
  const counter = new Counter({ stopwords: [] });
  counter.feed("beta alpha\nalpha beta");
  assert.deepEqual(counter.repeats().map((o) => o.key), ["beta", "alpha"]);
});

check("per thousand uses counted words", () => {
  const counter = new Counter({ stopwords: [] });
  counter.feed("word other word other");
  assert.equal(counter.perThousand(counter.repeats()[0]), 500);
});

check("the same line is listed once", () => {
  const counter = new Counter({ stopwords: [] });
  counter.feed("walk walk walk");
  assert.deepEqual(counter.repeats()[0].lines, [1]);
});

check("arabic spellings count as one word", () => {
  const counter = new Counter({ stopwords: [] });
  counter.feed("أحمد قال\nاحمد كتب");
  assert.equal(counter.repeats().length, 1);
  assert.equal(counter.repeats()[0].count, 2);
});

check("top limits the result", () => {
  const counter = new Counter({ stopwords: [], top: 2 });
  counter.feed("a b a b c c d d");
  assert.equal(counter.repeats().length, 2);
});

check("a repeated phrase is found", () => {
  const phrases = new PhraseCounter({ size: 3 });
  phrases.feed("the same words here\nthe same words there");
  assert.equal(phrases.repeats()[0].shown, "the same words");
});

check("a phrase does not cross a line break", () => {
  const phrases = new PhraseCounter({ size: 2 });
  phrases.feed("alpha\nbeta alpha\nbeta");
  assert.deepEqual(phrases.repeats(), []);
});

check("a phrase inside one line is still counted", () => {
  const phrases = new PhraseCounter({ size: 2 });
  phrases.feed("alpha beta\nalpha beta");
  assert.deepEqual(phrases.repeats().map((o) => o.shown), ["alpha beta"]);
});

check("a voweled word is one token", () => {
  const found = tokensInLine("كِتَابٌ كتاب", 1);
  assert.deepEqual(found.map((t) => t.key), ["كتاب", "كتاب"]);
});

check("a phrase needs two words", () => {
  assert.throws(() => new PhraseCounter({ size: 1 }));
});

check("the built-in stopword lists are not empty", () => {
  assert.ok(ENGLISH_STOPWORDS.length > 30);
  assert.ok(ARABIC_STOPWORDS.length > 30);
});

check("the two built-in lists fold to the same keys on both sides", () => {
  for (const word of ["أنا", "إلى", "على"]) assert.equal(ARABIC_STOPWORDS.map(foldWord).includes(foldWord(word)), true);
});

console.log(`browser engine: ${passed} checks passed`);
if (process.exitCode) console.error("some checks failed");
