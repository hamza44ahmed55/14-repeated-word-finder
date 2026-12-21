"""Count words and phrases in a hash map, keeping the first place each appeared.

Two maps do the work. ``counts`` maps a folded word to how often it was seen and
where it was seen first; ``phrases`` maps a tuple of folded words to the same.
A tuple is used as the key for a phrase because a list cannot be a key: a hash
map finds a key by its hash, and the hash has to stay the same for as long as
the key is in the map, which is only true for an immutable value.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Iterator

from .normalize import fold_word
from .tokens import Token, tokens_in_line


@dataclass
class Occurrence:
    """One counted key: how many times, and where it was first seen."""

    key: str
    shown: str
    count: int = 0
    first_line: int = 0
    first_column: int = 0
    lines: list[int] = field(default_factory=list)

    def add(self, token: Token) -> None:
        self.count += 1
        if self.first_line == 0:
            self.first_line = token.line
            self.first_column = token.column
            self.shown = token.text
        if not self.lines or self.lines[-1] != token.line:
            self.lines.append(token.line)


class Counter:
    """Count words, skipping stopwords and words shorter than ``min_length``."""

    def __init__(self, stopwords: Iterable[str] = (), min_length: int = 1) -> None:
        self.stopwords = {fold_word(w) for w in stopwords if w.strip()}
        self.min_length = max(1, min_length)
        self.words: dict[str, Occurrence] = {}
        self.seen = 0          # words looked at
        self.counted = 0       # words actually counted
        self.skipped_stop = 0
        self.skipped_short = 0
        self.line = 1

    def feed_line(self, line: str) -> None:
        """Count one line of text."""
        for token in tokens_in_line(line, self.line):
            self.feed_token(token)
        self.line += 1

    def feed_token(self, token: Token) -> None:
        self.seen += 1
        key = token.key
        if not key:
            return
        if key in self.stopwords:
            self.skipped_stop += 1
            return
        if len(key) < self.min_length:
            self.skipped_short += 1
            return
        self.counted += 1
        found = self.words.get(key)
        if found is None:
            found = Occurrence(key=key, shown=token.text)
            self.words[key] = found
        found.add(token)

    def feed(self, text: str) -> None:
        """Count a whole string."""
        for line in text.splitlines():
            self.feed_line(line)

    def repeats(self, min_count: int = 2, top: int | None = None) -> list[Occurrence]:
        """Words used at least ``min_count`` times, most used first.

        Ties are broken by where the word first appeared, so the same text always
        gives the same order: a dictionary has no order of its own.
        """
        found = [o for o in self.words.values() if o.count >= max(2, min_count)]
        found.sort(key=lambda o: (-o.count, o.first_line, o.first_column))
        return found[:top] if top else found

    def share_per_thousand(self, occurrence: Occurrence) -> float:
        """How often the word appears per 1000 counted words."""
        if self.counted == 0:
            return 0.0
        return occurrence.count * 1000.0 / self.counted


class PhraseCounter:
    """Count phrases of ``size`` words, so a repeated sentence opener shows up.

    Phrases are counted exactly as written, function words included: a repeated
    phrase is a fact about the text, and dropping "the" from it would report a
    phrase the writer never wrote. ``--ignore`` therefore only affects the word
    counts, not the phrases.
    """

    def __init__(self, size: int = 3, min_length: int = 1) -> None:
        if size < 2:
            raise ValueError("a phrase needs at least two words")
        self.size = size
        self.min_length = max(1, min_length)
        self.phrases: dict[tuple[str, ...], Occurrence] = {}
        self.window: list[Token] = []
        self.line = 1
        self.seen = 0

    def feed_line(self, line: str) -> None:
        # A phrase is a run of words on one line: a line break ends it, so two
        # words that happen to sit at the end and the start of a line are not
        # reported as a phrase the writer never wrote.
        self.window.clear()
        for token in tokens_in_line(line, self.line):
            self._feed_token(token)
        self.line += 1

    def _feed_token(self, token: Token) -> None:
        if not token.key or len(token.key) < self.min_length:
            # A word with no letters still separates two phrases: "the quick" and
            # "quick brown" must not be joined across it.
            self.window.clear()
            return
        self.seen += 1
        self.window.append(token)
        if len(self.window) > self.size:
            self.window.pop(0)
        if len(self.window) == self.size:
            key = tuple(t.key for t in self.window)
            found = self.phrases.get(key)
            if found is None:
                first = self.window[0]
                found = Occurrence(key=" ".join(key), shown=" ".join(t.text for t in self.window),
                                   first_line=first.line, first_column=first.column)
                self.phrases[key] = found
            found.count += 1
            last = self.window[-1]
            if not found.lines or found.lines[-1] != last.line:
                found.lines.append(last.line)

    def feed(self, text: str) -> None:
        for line in text.splitlines():
            self.feed_line(line)

    def repeats(self, min_count: int = 2, top: int | None = None) -> list[Occurrence]:
        found = [o for o in self.phrases.values() if o.count >= max(2, min_count)]
        found.sort(key=lambda o: (-o.count, o.first_line, o.first_column))
        return found[:top] if top else found
