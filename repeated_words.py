#!/usr/bin/env python3
"""Read text and show the words it repeats.

    python3 repeated_words.py article.txt
    python3 repeated_words.py article.txt --top 5 --min-count 3 --phrases 3
"""

import sys

from wordrepeat.cli import main

if __name__ == "__main__":
    sys.exit(main())
