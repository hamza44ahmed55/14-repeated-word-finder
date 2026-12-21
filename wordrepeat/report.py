"""Turn counts into something a writer can act on.

The text report is a table a person reads in a terminal; the JSON report is the
same numbers for another program. Both name the line where the word was first
seen and the lines where it came back, because a count without a place is a
number the writer cannot check.
"""

from __future__ import annotations

import json
from typing import Sequence

from .count import Counter, Occurrence


def format_number(value: float) -> str:
    """One decimal place, without a trailing .0 that adds nothing."""
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


def text_report(source: str, counter: Counter, repeats: Sequence[Occurrence], limit: int = 3) -> str:
    """A plain table: the word, how often, how often per 1000 words, where."""
    lines = []
    lines.append(f"{source}: {counter.seen} words, {counter.counted} counted")
    lines.append(f"  {counter.skipped_stop} skipped as stopwords, {counter.skipped_short} too short")
    if not repeats:
        lines.append("  no word reaches the threshold for a repeat.")
        return "\n".join(lines)
    width = max(len(o.shown) for o in repeats)
    width = min(max(width, 4), 24)
    lines.append(f"  {'word'.ljust(width)}  times  per 1000  first line  also on")
    for found in repeats:
        shown = found.shown if len(found.shown) <= width else found.shown[: width - 1] + "\u2026"
        others = [str(n) for n in found.lines[1:][:limit]]
        also = ", ".join(others) if others else "-"
        lines.append(
            f"  {shown.ljust(width)}  {str(found.count).rjust(5)}  "
            f"{format_number(counter.share_per_thousand(found)).rjust(8)}  "
            f"{str(found.first_line).rjust(10)}  {also}"
        )
    return "\n".join(lines)


def json_report(source: str, counter: Counter, repeats: Sequence[Occurrence]) -> dict:
    """The same numbers as a structure, for a caller that is not a person."""
    return {
        "source": source,
        "words_seen": counter.seen,
        "words_counted": counter.counted,
        "skipped_stopwords": counter.skipped_stop,
        "skipped_short": counter.skipped_short,
        "repeats": [
            {
                "word": found.shown,
                "key": found.key,
                "count": found.count,
                "per_thousand": round(counter.share_per_thousand(found), 2),
                "first_line": found.first_line,
                "lines": found.lines,
            }
            for found in repeats
        ],
    }


def phrase_report(source: str, phrases: Sequence[Occurrence], size: int) -> dict:
    """Repeated phrases, the same shape as the word report."""
    return {
        "source": source,
        "phrase_size": size,
        "repeats": [
            {
                "phrase": found.shown,
                "count": found.count,
                "first_line": found.first_line,
                "lines": found.lines,
            }
            for found in phrases
        ],
    }


def dumps(payload) -> str:
    """JSON with Arabic left readable rather than escaped."""
    return json.dumps(payload, ensure_ascii=False, indent=2)
