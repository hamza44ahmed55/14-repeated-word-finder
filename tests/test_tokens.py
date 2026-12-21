import unittest

from wordrepeat.tokens import tokenize, tokens_in_line


class TokenTest(unittest.TestCase):
    def test_words_carry_their_column(self):
        found = tokens_in_line("كتب أحمد هنا", 4)
        self.assertEqual([t.text for t in found], ["كتب", "أحمد", "هنا"])
        self.assertEqual([t.column for t in found], [1, 5, 10])
        self.assertTrue(all(t.line == 4 for t in found))

    def test_key_is_the_folded_word(self):
        found = tokens_in_line("أحمد", 1)
        self.assertEqual(found[0].text, "أحمد")
        self.assertEqual(found[0].key, "احمد")

    def test_punctuation_is_not_a_word(self):
        found = tokens_in_line("انتهى. ثم؟ بدأ!", 1)
        self.assertEqual([t.text for t in found], ["انتهى", "ثم", "بدأ"])

    def test_apostrophes_and_hyphens_keep_a_word_whole(self):
        found = tokens_in_line("don't re-read it", 1)
        self.assertEqual([t.text for t in found], ["don't", "re-read", "it"])

    def test_digits_are_tokens(self):
        found = tokens_in_line("line 12 of 340", 1)
        self.assertEqual([t.key for t in found], ["line", "12", "of", "340"])

    def test_lines_are_numbered_from_the_first(self):
        found = tokenize("one two\nthree")
        self.assertEqual([(t.key, t.line) for t in found], [("one", 1), ("two", 1), ("three", 2)])

    def test_a_voweled_word_is_one_token(self):
        found = tokens_in_line("كِتَابٌ كتاب", 1)
        self.assertEqual([t.text for t in found], ["كِتَابٌ", "كتاب"])
        self.assertEqual([t.key for t in found], ["كتاب", "كتاب"])
        self.assertEqual([t.column for t in found], [1, 9])

    def test_a_tatweel_does_not_break_a_word(self):
        found = tokens_in_line("كتـــاب هنا", 1)
        self.assertEqual([t.key for t in found], ["كتاب", "هنا"])

    def test_a_line_of_punctuation_yields_nothing(self):
        self.assertEqual(tokens_in_line("— ؟ !", 2), [])


if __name__ == "__main__":
    unittest.main()
