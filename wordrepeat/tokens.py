"""Cut text into words without losing where each one came from.

A count on its own is not usable: the writer has to be able to jump to the line
that repeats. The tokenizer therefore returns the word, its folded key, the
line number and the character column, and it works line by line so a caller can
feed a large file in pieces without loading it whole.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .normalize import fold_word

# A word is a run of letters, optionally joined by an apostrophe or a hyphen
# (so "don't" and "well-known" stay one word), or a run of digits. \w with
# re.UNICODE covers Arabic letters but not the combining marks that print as
# short vowels, so the marks are named here: without them كِتَابٌ would be cut
# into three pieces and the count would be of fragments.
_MARK = "\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640"
_LETTER = r"[^\W\d_]"
_UNIT = rf"{_LETTER}[{_MARK}]*"
_WORD = re.compile(rf"(?:{_UNIT})+(?:['\u2019\-](?:{_UNIT})+)*|\d+", re.UNICODE)


@dataclass(frozen=True)
class Token:
    """One word as it appeared, plus the key it is counted under."""

    text: str
    key: str
    line: int
    column: int


def tokens_in_line(line: str, line_number: int) -> list[Token]:
    """Return every word in one line, in order, with its column."""
    found = []
    for match in _WORD.finditer(line):
        text = match.group(0)
        found.append(Token(text=text, key=fold_word(text), line=line_number, column=match.start() + 1))
    return found


def tokenize(text: str, first_line: int = 1) -> list[Token]:
    """Tokenize a whole string, numbering lines from ``first_line``."""
    out = []
    for offset, line in enumerate(text.splitlines()):
        out.extend(tokens_in_line(line, first_line + offset))
    return out
