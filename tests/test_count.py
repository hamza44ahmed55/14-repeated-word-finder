import unittest

from wordrepeat.count import Counter, PhraseCounter


class CounterTest(unittest.TestCase):
    def test_counts_and_first_place(self):
        counter = Counter()
        counter.feed("the walk goes on\nthe walk ends")
        found = {o.key: o for o in counter.repeats(2)}
        self.assertEqual(found["walk"].count, 2)
        self.assertEqual(found["walk"].first_line, 1)
        self.assertEqual(found["walk"].lines, [1, 2])

    def test_a_word_used_once_is_not_a_repeat(self):
        counter = Counter()
        counter.feed("alpha beta gamma")
        self.assertEqual(counter.repeats(2), [])

    def test_stopwords_are_folded_before_comparing(self):
        counter = Counter(stopwords=["أنا"])
        counter.feed("انا هنا انا هنا")
        self.assertEqual(counter.skipped_stop, 2)
        self.assertEqual([o.key for o in counter.repeats(2)], ["هنا"])

    def test_short_words_can_be_ignored(self):
        counter = Counter(min_length=4)
        counter.feed("و ثم و ثم folder folder")
        self.assertEqual([o.key for o in counter.repeats(2)], ["folder"])

    def test_ties_keep_the_order_of_first_appearance(self):
        counter = Counter()
        counter.feed("beta alpha\nalpha beta")
        self.assertEqual([o.key for o in counter.repeats(2)], ["beta", "alpha"])

    def test_share_per_thousand_uses_counted_words(self):
        counter = Counter()
        counter.feed("word other word other")
        top = counter.repeats(2)[0]
        self.assertAlmostEqual(counter.share_per_thousand(top), 500.0)

    def test_share_per_thousand_of_nothing_is_zero(self):
        counter = Counter()
        self.assertEqual(counter.share_per_thousand(type("X", (), {"count": 0})()), 0.0)

    def test_the_same_line_is_listed_once(self):
        counter = Counter()
        counter.feed("walk walk walk")
        found = counter.repeats(2)[0]
        self.assertEqual(found.count, 3)
        self.assertEqual(found.lines, [1])

    def test_arabic_spellings_count_as_one_word(self):
        counter = Counter()
        counter.feed("أحمد قال\nاحمد كتب")
        self.assertEqual(len(counter.repeats(2)), 1)

    def test_top_limits_the_result(self):
        counter = Counter()
        counter.feed("a b a b c c d d")
        self.assertEqual(len(counter.repeats(2, top=2)), 2)


class PhraseCounterTest(unittest.TestCase):
    def test_repeated_three_word_phrase(self):
        counter = PhraseCounter(size=3)
        counter.feed("the same words here\nthe same words there")
        self.assertEqual(counter.repeats(2)[0].shown, "the same words")

    def test_a_phrase_does_not_cross_a_line_break(self):
        counter = PhraseCounter(size=2)
        # "alpha beta" exists only across the break, so it must not be counted.
        counter.feed("alpha\nbeta alpha\nbeta")
        self.assertEqual(counter.repeats(2), [])

    def test_a_phrase_inside_one_line_is_still_counted(self):
        counter = PhraseCounter(size=2)
        counter.feed("alpha beta\nalpha beta")
        self.assertEqual([o.shown for o in counter.repeats(2)], ["alpha beta"])

    def test_a_phrase_keeps_its_function_words(self):
        counter = PhraseCounter(size=3)
        counter.feed("the same words here\nthe same words there")
        self.assertEqual(counter.repeats(2)[0].shown, "the same words")

    def test_a_number_still_separates_two_phrases(self):
        counter = PhraseCounter(size=2, min_length=2)
        counter.feed("alpha 7 beta\nalpha 7 beta")
        self.assertEqual(counter.repeats(2), [])

    def test_keys_are_immutable_tuples(self):
        counter = PhraseCounter(size=2)
        counter.feed("one two one two")
        for key in counter.phrases:
            self.assertIsInstance(key, tuple)
            hash(key)  # a key that could change would not be hashable

    def test_a_phrase_needs_two_words(self):
        with self.assertRaises(ValueError):
            PhraseCounter(size=1)


if __name__ == "__main__":
    unittest.main()
