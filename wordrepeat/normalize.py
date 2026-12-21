"""Fold a word to one spelling before it is counted.

Arabic gives the same word several written shapes: the hamza forms of alef,
alef maqsura against yeh, teh marbuta against heh, the short vowels and the
tatweel that are written for look rather than meaning. An English word changes
shape with a capital letter. Counting raw strings therefore splits one word
across several keys and hides the repetition the writer wanted to see, so every
word is folded once, on the way in, and the folded form is the hash-map key.
"""

from __future__ import annotations

import re

# Harakat, tanween, shadda, sukun, the Quranic marks and the tatweel.
_MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")

# Letters that Arabic writes more than one way in ordinary text.
_LETTERS = {
    "\u0623": "\u0627",  # أ -> ا
    "\u0625": "\u0627",  # إ -> ا
    "\u0622": "\u0627",  # آ -> ا
    "\u0671": "\u0627",  # ٱ -> ا
    "\u0649": "\u064a",  # ى -> ي
    "\u0626": "\u064a",  # ئ -> ي
    "\u0624": "\u0648",  # ؤ -> و
    "\u0629": "\u0647",  # ة -> ه
}

# Arabic-Indic and extended Arabic-Indic digits become ASCII digits so ٣ and 3
# are the same number.
_DIGITS = str.maketrans(
    "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
    "\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9",
    "01234567890123456789",
)

_TRANSLATE = str.maketrans(_LETTERS)


def strip_marks(text: str) -> str:
    """Drop the marks that are written for pronunciation, not for meaning."""
    return _MARKS.sub("", text)


def fold(text: str) -> str:
    """Return the form used as a counting key: no marks, folded letters, lower case."""
    return strip_marks(text).translate(_TRANSLATE).translate(_DIGITS).lower()


_ONE_LETTER_PREFIXES = "\u0648\u0641\u0628\u0643\u0644"  # و ف ب ك ل


def strip_prefix(word: str) -> str:
    """Take off the article, and the one-letter word in front of it.

    Arabic writes "the coffee" as القهوة and "and the coffee" as والقهوة, so the
    same noun arrives under four keys and the count hides the habit. The rule
    here is deliberately conservative and only fires when what is left is still a
    word of three letters or more: القهوة and والقهوة both become قهوة, while كلب
    (a dog, not "the dog") and الله are left alone. It is an approximation, and
    the README says so.
    """
    if len(word) > 4 and word.startswith("\u0627\u0644"):          # ال
        return word[2:]
    if len(word) > 5 and word[0] in _ONE_LETTER_PREFIXES and word[1:].startswith("\u0627\u0644"):
        return word[3:]                                               # وال بال فال كال لال
    if len(word) > 5 and word.startswith("\u0644\u0644"):          # لل
        return word[2:]
    return word


def fold_word(word: str) -> str:
    """Fold one word the way the tokenizer hands it over: spelling, then prefix."""
    return strip_prefix(fold(word))


def fold_line(text: str) -> str:
    """Fold a line, keeping the spaces and punctuation in place.

    Used where the original text has to stay readable but the words inside it
    have to compare equal: highlighting, searching for a word in its line.
    """
    return fold(text)
