"""Count the words a text repeats, in Arabic or English, and show where they come back."""

from .count import Counter, Occurrence, PhraseCounter
from .normalize import fold_word, strip_marks
from .tokens import Token, tokenize

__all__ = [
    "Counter",
    "Occurrence",
    "PhraseCounter",
    "Token",
    "fold_word",
    "strip_marks",
    "tokenize",
]
