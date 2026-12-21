# الكلمة اللي بتتكرر · The word you keep using

You finish the piece, read it back, and it sounds fine. Then someone points out
that you wrote "بس" eleven times, or "actually" nine times, and you cannot see it
because every one of them is in a different sentence. A word processor counts
pages, not habits. Searching for a word tells you it is there, not how often it
came back or where. And in Arabic the same word is written more than one way:
أحمد and احمد are one person, على and علي are one word, and the short vowels that
print as small marks are not part of the word at all, so a plain search finds
half the repeats and calls it a day.

**The idea:** counting words is a hash map, one entry per word, and the word has
to be folded to a single spelling *before* it becomes the key, because a key that
can still change shape is a key that splits one word into three. That is the same
map a spell checker keeps its frequency list in, the same map a search index uses
for its terms, and the same map behind the "repeated words" pass in an editor's
style check.

Live page: https://hamza44ahmed55.github.io/14-repeated-word-finder/

## What it does

```bash
python3 repeated_words.py article.txt
python3 repeated_words.py article.txt --top 5 --min-count 3
python3 repeated_words.py article.txt --phrases 3      # repeated phrases too
python3 repeated_words.py article.txt --json           # for another program
python3 repeated_words.py notes/ --min-length 4 --ignore my-words.txt
```

The table names the word, how many times it was used, how often per thousand
counted words, the line it first appeared on, and the next lines it came back on.
A count with no place is a number the writer cannot check.

```
article.txt: 1038 words, 628 counted
  410 skipped as stopwords, 0 too short
  word    times  per 1000  first line  also on
  folder     21      33.4           3  5, 6, 9
  walk       10      15.9          59  62, 66, 71
```

## What it does with a real file

- **Folds the spelling before counting.** The alef forms (أ إ آ ٱ) become one
  letter, alef maqsura becomes yeh, teh marbuta becomes heh, the short vowels and
  the tatweel are dropped, Arabic-Indic digits become ASCII digits, and English
  is lowercased. The article comes off too (القهوة and قهوة are one word), and so
  does a one-letter prefix in front of it (والقهوة, بالقهوة, للقهوة), but only when
  three letters or more are left, so كلب stays a dog and الله is left alone: that
  last rule is an approximation, and a real Arabic stemmer would do better. The
  folded form is the key; the word as you wrote it is what the report shows.
- **Reads the file in 64 KB pieces**, so a book-sized file is never held in
  memory whole, and a word or an Arabic letter that falls across a chunk boundary
  is still one word: the decoder keeps the unfinished bytes and the reader keeps
  the unfinished line.
- **Says what failed instead of guessing.** A missing file, a folder given where
  a file was expected, bytes that are not valid UTF-8, a file that ends in the
  middle of a character, a stopword file that is not there: each one is named on
  stderr and the exit code is 1. One bad file in a list does not hide the good
  ones, which are still reported.
- **Sorts the same way every time.** Ties are broken by where the word first
  appeared, not by whatever order the map happens to hand out: a hash map has no
  order of its own.
- **Counts phrases as well as words.** `--phrases 3` reports three-word runs that
  repeat, exactly as written, function words included, because a phrase with its
  words removed is a phrase the writer never wrote. The phrase key is a tuple of
  words, not a list: a key has to be immutable, since a hash map finds it by its
  hash and that hash has to stay the same while the key is in the map.
- **Ignores the words that are frequent in any text** (a short English and Arabic
  list of function words), with `--keep-stopwords` to count them and `--ignore
  FILE` to add your own.

Exit codes: `0` when every file was read, `1` when a file or stopword list could
not be read, `2` when an option is not valid (a repeat needs at least two uses).

## The tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
node tests/test_repeat_js.js
```

66 Python tests cover the folding (each Arabic form, the article and the prefix
in front of it, a word that only looks like the article, diacritics, tatweel,
digits, English case, folding twice gives the same answer), the tokenizer (columns, line
numbers, apostrophes, hyphens, digits, a line of punctuation), the counting
(stopwords folded before comparing, ties in order of appearance, per-thousand
share, one line listed once, Arabic spellings merging), the phrase counter (a
phrase does not cross a line break, a number separates two phrases, keys are
immutable tuples), and the command line (missing file, folder, invalid UTF-8,
another encoding, JSON shape, Arabic left readable in JSON, extra stopwords,
refusals, two files, a bad file beside a good one) including a word and a
multi-byte letter split across a read boundary.

The browser suite (33 checks) runs the same rules against the page's own copy of
the counter, so the page and the tool cannot drift apart without a test failing.

## What it does not do, and where it is approximate

- **A stopword can hide a name.** على and علي fold to one key, so listing على as a
  stopword also drops علي, the name. The list is a convenience, not a truth;
  `--keep-stopwords` counts everything, and `--ignore FILE` adds your own words.
- **The report gives the lines a word came back on, not every position.** The JSON
  carries the line list and the first line and column; a full position for every
  hit is not exposed.
- **Phrases stay on one line.** A phrase that straddles a line break is not
  reported, because in a text file a line break is where the writer put one.
- **A line with no break in it is cut at a space past a megabyte** so the read
  stays bounded; a single word longer than that would be cut, and no real text
  has one.

## What is in the page

`docs/index.html` counts two invented pieces of writing, one Arabic and one
English, with the same folding and the same map. Tap a repeated word to see the
lines it came back in. Nothing is uploaded and nothing leaves the page; the text
is part of the page, not a file you have to hand over.

## License

MIT. See `LICENSE`.
