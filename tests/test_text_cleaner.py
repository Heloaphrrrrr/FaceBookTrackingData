import unittest
import unicodedata

from src.preprocessing.text_cleaner import clean_text, normalize_unicode


class TextCleanerTest(unittest.TestCase):
    def test_unicode_normalization(self):
        decomposed = "Sa\u0309n pha\u0302\u0309m to\u0302\u0301t"
        self.assertEqual(normalize_unicode(decomposed), unicodedata.normalize("NFC", decomposed))

    def test_url_email_phone_and_mention_tokens(self):
        text = "Shop xem http://example.com @miushop, mail a@test.com, sdt 0912 345 678"
        cleaned = clean_text(text)
        self.assertIn("url_token", cleaned)
        self.assertIn("mention_token", cleaned)
        self.assertIn("email_token", cleaned)
        self.assertIn("phone_token", cleaned)

    def test_hashtag_keeps_topic_word(self):
        cleaned = clean_text("San pham moi qua #GiaoHangNhanh")
        self.assertIn("giaohangnhanh", cleaned)
        self.assertNotIn("#", cleaned)

    def test_positive_and_negative_emoji_mapping(self):
        cleaned = clean_text("Hang dep qua 😍 nhung giao cham 😡")
        self.assertIn("emoji_positive", cleaned)
        self.assertIn("emoji_negative", cleaned)

    def test_slang_and_teencode_normalization(self):
        cleaned = clean_text("shop oi sp ok nhung minh ko nhan dc hang")
        self.assertIn("san pham", cleaned)
        self.assertIn("khong", cleaned)
        self.assertIn("duoc", cleaned)
        self.assertNotIn(" sp ", f" {cleaned} ")
        self.assertNotIn(" ko ", f" {cleaned} ")
        self.assertNotIn(" dc ", f" {cleaned} ")

    def test_size_m_is_not_changed_to_minh(self):
        cleaned = clean_text("shop oi con size M ko?")
        self.assertIn("size m", cleaned)
        self.assertNotIn("size minh", cleaned)

    def test_tfidf_mode_removes_punctuation(self):
        cleaned = clean_text("Shop oi!!! Hang dep khong?", mode="tfidf")
        self.assertNotIn("!", cleaned)
        self.assertNotIn("?", cleaned)

    def test_transformer_mode_keeps_sentence_shape(self):
        cleaned = clean_text("Shop oi!!! Hang dep khong?", mode="transformer")
        self.assertIn("!!!", cleaned)
        self.assertIn("?", cleaned)

    def test_empty_input(self):
        self.assertEqual(clean_text(None), "")
        self.assertEqual(clean_text(""), "")


if __name__ == "__main__":
    unittest.main()
