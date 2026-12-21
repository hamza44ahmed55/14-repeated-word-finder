## 1. What is still wrong, most serious first

1. `wordrepeat/tokens.py` — Arabic vowel marks split words before normalization: `كِتَابٌ كتاب` should report one key twice, but the first word is counted as fragments.
2. `wordrepeat/cli.py` — `MAX_LINE` silently turns one physical line into several and can cut a word in half; the resulting counts and locations are wrong.
3. `wordrepeat/count.py`, `wordrepeat/report.py` — The core promise is unmet: `walk walk walk` reports three uses but only one line and no way to locate the second or third hit.
4. `wordrepeat/normalize.py`, `wordrepeat/stopwords.py` — Lossy Arabic folding is mandatory: `على` (“on”) and `علي` (the name Ali) share a key, so the default stopword filter can hide the name.
5. `wordrepeat/count.py`, `tests/test_count.py` — The phrase window crosses line breaks and sentence punctuation, and uses folded keys despite claiming “exactly as written”; the no-crossing test never repeats a boundary pair, so it passes with the bug.
6. `wordrepeat/cli.py` — Codec lookup accepts non-text codecs such as `hex`, which can cause an uncaught exception, and the reported decode “byte” is decoder-buffer-relative, not a file offset.
7. `tests/test_normalize.py`, `tests/test_cli.py` — The tests miss the real failure paths: folding is tested without tokenization, and the long-line test accepts fake lines rather than checking counts and positions.

## 2. Smallest fixes for the three worst

1. **Tokenize the original Arabic word intact.** Let combining marks continue a letter run without starting one. Keep the original token text and start column, then fold the whole token. Add an end-to-end test for `كِتَابٌ كتاب`: two hits for `كتاب`, at columns 1 and 9.
2. **Reject overlong lines instead of inventing breaks.** Use a bounded read in text mode with strict decoding and universal newlines. If a physical line exceeds the limit, raise `ReadError` with the path and line number. Test both a line exactly at the limit and a word that straddles it.
3. **Keep one `(line, column)` per hit.** Expose all positions in JSON, using the start of each phrase for phrase hits. In terminal output, show a short `line:column` list and say how many hits were omitted. That gives writers a usable way to jump to repeats without adding a new subsystem.

## 3. Interface defects, not matters of taste

- **The phone-width and RTL requirements are unmet in the supplied files.** There is no page to review. The terminal report is a fixed-column table with no bidi isolation between Arabic words and numeric fields; it is not a substitute for a responsive RTL-capable page.
- **`--keep-stopwords --ignore FILE` silently discards `FILE`.** The help describes `--keep-stopwords` in terms of the built-in list; either honor the custom list or reject the combination.
- **`--json` changes its top-level type based on how many files succeed.** Two requested files give an array if both succeed and an object if only one succeeds. Pick a stable shape.
- **The empty-result message can be false.** With `--min-count 3`, a word used twice can produce “no word is used more than once.” Say “no words meet the threshold.”
- **`--min-length 0` silently becomes 1, and the short-word skip count is hidden unless a stopword was also skipped.** Validate the option at the CLI and report the two skip counts independently.
