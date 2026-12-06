"""Hidden tests for CODE-S. The graded module sits next to this file as slugify.py."""
import unittest

from slugify import slugify


class Result(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_accents(self):
        self.assertEqual(slugify("  Café déjà vu  "), "cafe-deja-vu")

    def test_symbols_collapse(self):
        self.assertEqual(slugify("C++ & Rust"), "c-rust")

    def test_fullwidth_folds_to_ascii(self):
        self.assertEqual(slugify("Ｆｕｌｌ　Ｗｉｄｔｈ"), "full-width")

    def test_ligature_decomposes(self):
        self.assertEqual(slugify("ﬁle"), "file")

    def test_non_ascii_dropped(self):
        self.assertEqual(slugify("日本語 title"), "title")

    def test_umlauts(self):
        self.assertEqual(slugify("Ünïcödé"), "unicode")

    def test_edge_dashes(self):
        self.assertEqual(slugify("---a---b---"), "a-b")

    def test_digits_kept(self):
        self.assertEqual(slugify("x1 y2"), "x1-y2")

    def test_whitespace_kinds(self):
        self.assertEqual(slugify("Tab\tand\nnewline"), "tab-and-newline")

    def test_default_max_len(self):
        self.assertEqual(slugify("a" * 100), "a" * 60)

    def test_cut_mid_word(self):
        self.assertEqual(slugify("abc def ghi", max_len=5), "abc-d")

    def test_cut_strips_trailing_dash(self):
        self.assertEqual(slugify("abc def ghi", max_len=4), "abc")

    def test_exact_length(self):
        self.assertEqual(slugify("abc", max_len=3), "abc")

    def test_max_len_one(self):
        self.assertEqual(slugify("Zebra", max_len=1), "z")


class Errors(unittest.TestCase):
    def check(self, exc, msg, *args, **kwargs):
        with self.assertRaises(exc) as ctx:
            slugify(*args, **kwargs)
        self.assertIs(type(ctx.exception), exc)
        self.assertEqual(str(ctx.exception), msg)

    def test_text_not_str(self):
        self.check(TypeError, "text must be a string", None)

    def test_bytes_not_str(self):
        self.check(TypeError, "text must be a string", b"abc")

    def test_text_checked_first(self):
        self.check(TypeError, "text must be a string", None, max_len=0)

    def test_max_len_zero(self):
        self.check(ValueError, "max_len must be a positive integer", "abc", max_len=0)

    def test_max_len_negative(self):
        self.check(ValueError, "max_len must be a positive integer", "abc", max_len=-3)

    def test_max_len_bool(self):
        self.check(ValueError, "max_len must be a positive integer", "abc", max_len=True)

    def test_max_len_float(self):
        self.check(ValueError, "max_len must be a positive integer", "abc", max_len=2.5)

    def test_nothing_left_symbols(self):
        self.check(ValueError, "nothing left to slug", "!!!")

    def test_nothing_left_non_ascii(self):
        self.check(ValueError, "nothing left to slug", "日本語")

    def test_sharp_s_has_no_decomposition(self):
        self.check(ValueError, "nothing left to slug", "ß")

    def test_empty_string(self):
        self.check(ValueError, "nothing left to slug", "")


if __name__ == "__main__":
    unittest.main()
