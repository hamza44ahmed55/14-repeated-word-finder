import unittest

from wordrepeat.normalize import fold, fold_word, strip_marks


class NormalizeTest(unittest.TestCase):
    def test_alef_forms_fold_to_one_letter(self):
        for word in ["أحمد", "إحمد", "آحمد", "ٱحمد"]:
            self.assertEqual(fold_word(word), "احمد")

    def test_alef_maqsura_and_yeh_are_one_word(self):
        self.assertEqual(fold_word("على"), fold_word("علي"))

    def test_teh_marbuta_and_heh_are_one_word(self):
        self.assertEqual(fold_word("مدرسة"), fold_word("مدرسه"))

    def test_short_vowels_are_dropped(self):
        self.assertEqual(fold_word("مَدْرَسَة"), fold_word("مدرسة"))
        self.assertEqual(strip_marks("كِتَابٌ"), "كتاب")

    def test_tatweel_is_dropped(self):
        self.assertEqual(fold_word("كتـــاب"), "كتاب")

    def test_english_is_lowercased(self):
        self.assertEqual(fold_word("Folder"), "folder")
        self.assertEqual(fold_word("FOLDER"), fold_word("folder"))

    def test_arabic_digits_become_ascii(self):
        self.assertEqual(fold_word("٣٤٥"), "345")
        self.assertEqual(fold_word("۳۴۵"), "345")
        self.assertEqual(fold_word("٣٤٥"), fold_word("345"))

    def test_folding_leaves_spaces_and_punctuation_alone(self):
        self.assertEqual(fold("أحمد، على."), "احمد، علي.")

    def test_the_article_comes_off(self):
        self.assertEqual(fold_word("القهوة"), fold_word("قهوة"))

    def test_a_prefix_in_front_of_the_article_comes_off(self):
        for word in ["والقهوة", "بالقهوة", "فالقهوة", "كالقهوة", "للقهوة"]:
            self.assertEqual(fold_word(word), "قهوه", word)

    def test_a_word_that_only_looks_like_the_article_is_left_alone(self):
        self.assertEqual(fold_word("كلب"), "كلب")
        self.assertEqual(fold_word("الله"), "الله")

    def test_folding_is_idempotent(self):
        once = fold_word("الأَسْئِلَة")
        self.assertEqual(fold_word(once), once)

    def test_empty_string_folds_to_empty(self):
        self.assertEqual(fold_word(""), "")
        self.assertEqual(fold_word("\u0640\u064b"), "")


if __name__ == "__main__":
    unittest.main()
