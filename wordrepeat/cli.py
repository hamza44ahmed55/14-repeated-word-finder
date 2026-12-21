"""The command line: read a file in pieces, count, print, and say what failed.

Reading is done in chunks so a large file is never held in memory whole, and a
word that falls across a chunk boundary is still one word: the decoder keeps the
unfinished bytes and the reader keeps the unfinished line.
"""

from __future__ import annotations

import argparse
import codecs
import sys
from pathlib import Path

from .count import Counter, PhraseCounter
from .report import dumps, json_report, text_report
from .stopwords import default_stopwords

CHUNK = 64 * 1024
# A file with no line break at all (a minified export, a single log line) would
# otherwise grow the pending buffer until the whole file is in memory, which is
# the one thing reading in pieces is meant to avoid. Past this, the text so far is
# handed over as a line and the read carries on.
MAX_LINE = 1024 * 1024


class ReadError(Exception):
    """A file that could not be read or decoded, named so the message is useful."""


def read_lines(path: Path, encoding: str):
    """Yield the lines of a file without loading it whole."""
    decoder = codecs.getincrementaldecoder(encoding)(errors="strict")
    pending = ""
    try:
        with path.open("rb") as handle:
            while True:
                chunk = handle.read(CHUNK)
                if not chunk:
                    break
                try:
                    text = decoder.decode(chunk)
                except UnicodeDecodeError as error:
                    raise ReadError(
                        f"{path}: not valid {encoding} near byte {error.start}: {error.reason}"
                    ) from None
                pending += text
                while "\n" in pending:
                    line, pending = pending.split("\n", 1)
                    yield line
                if len(pending) > MAX_LINE:
                    # Cut at a space so no word is split in half; a line with no
                    # space at all is the one case where a word has to be cut.
                    cut = pending.rfind(" ")
                    if cut <= 0:
                        cut = len(pending)
                    yield pending[:cut]
                    pending = pending[cut:].lstrip(" ")
        try:
            pending += decoder.decode(b"", final=True)
        except UnicodeDecodeError as error:
            raise ReadError(f"{path}: the file ends in the middle of a character: {error.reason}") from None
    except OSError as error:
        raise ReadError(f"{path}: {error.strerror or error}") from None
    for line in pending.split("\n"):
        yield line


def load_stopwords(path: str | None, include_builtin: bool = True) -> list[str]:
    """The built-in list (unless asked to leave it out), plus the caller's words."""
    words = default_stopwords() if include_builtin else []
    if path:
        try:
            words.extend(Path(path).read_text(encoding="utf-8").split())
        except OSError as error:
            raise ReadError(f"{path}: {error.strerror or error}") from None
        except UnicodeDecodeError:
            raise ReadError(f"{path}: not valid UTF-8") from None
    return words


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repeated_words",
        description="Count the words a text repeats, and show where they come back.",
    )
    parser.add_argument("paths", nargs="+", help="text files to read")
    parser.add_argument("--top", type=int, default=10, help="how many repeats to show (default 10)")
    parser.add_argument("--min-count", type=int, default=2, help="fewest uses to count as a repeat (default 2)")
    parser.add_argument("--min-length", type=int, default=1, help="ignore words shorter than this")
    parser.add_argument("--ignore", metavar="FILE", help="extra stopwords, one per line")
    parser.add_argument("--keep-stopwords", action="store_true", help="count every word, including the built-in list")
    parser.add_argument("--phrases", type=int, metavar="N", help="also show phrases of N words that repeat")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    parser.add_argument("--encoding", default="utf-8", help="text encoding (default utf-8)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.top < 1:
        parser.error("--top must be 1 or more")
    if args.min_count < 2:
        parser.error("--min-count must be 2 or more: a word used once is not a repeat")
    if args.phrases is not None and args.phrases < 2:
        parser.error("--phrases needs 2 or more words")
    if args.min_length < 1:
        parser.error("--min-length must be 1 or more")

    try:
        codec = codecs.lookup(args.encoding)
    except LookupError:
        parser.error(f"unknown encoding: {args.encoding}")
    if not getattr(codec, "_is_text_encoding", True):
        parser.error(f"{args.encoding} is not a text encoding: it turns bytes into bytes")

    try:
        stopwords = load_stopwords(args.ignore, include_builtin=not args.keep_stopwords)
    except ReadError as error:
        print(f"repeated_words: {error}", file=sys.stderr)
        return 1

    failures = 0
    payloads = []
    for raw in args.paths:
        path = Path(raw)
        if path.is_dir():
            print(f"repeated_words: {path}: is a folder, not a file", file=sys.stderr)
            failures += 1
            continue
        counter = Counter(stopwords=stopwords, min_length=args.min_length)
        phrases = PhraseCounter(size=args.phrases, min_length=args.min_length) if args.phrases else None
        try:
            for line in read_lines(path, args.encoding):
                counter.feed_line(line)
                if phrases is not None:
                    phrases.feed_line(line)
        except ReadError as error:
            print(f"repeated_words: {error}", file=sys.stderr)
            failures += 1
            continue
        repeats = counter.repeats(min_count=args.min_count, top=args.top)
        if args.json:
            payload = json_report(str(path), counter, repeats)
            if phrases is not None:
                payload["phrases"] = phrase_report(str(path), phrases.repeats(args.min_count, args.top), args.phrases)["repeats"]
            payloads.append(payload)
        else:
            print(text_report(str(path), counter, repeats))
            if phrases is not None:
                found = phrases.repeats(args.min_count, args.top)
                if found:
                    print(f"  phrases of {args.phrases} words that repeat:")
                    for phrase in found:
                        print(f"    {phrase.count}x  {phrase.shown}  (line {phrase.first_line})")
    if args.json:
        if len(payloads) == 1:
            print(dumps(payloads[0]))
        else:
            print(dumps(payloads))
    return 1 if failures else 0
