"""Tests for tools/bidi_ar_en.py. Run: python -m unittest discover tests"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

from bidi_ar_en import _DEMO, check, strip_isolates, wrap  # noqa: E402


class WrapTests(unittest.TestCase):
    def test_demo_cases(self):
        for source, expected in _DEMO:
            with self.subTest(source=source):
                self.assertEqual(wrap(source), expected)

    def test_html_keeps_thousands_separator_inside_span(self):
        self.assertEqual(
            wrap("السعر $5,000 شامل الـVAT.", mode="html"),
            'السعر <span dir="ltr">$5,000</span> شامل الـ<span dir="ltr">VAT</span>.',
        )

    def test_lrm_keeps_thousands_separator_inside_marks(self):
        self.assertEqual(wrap("السعر $5,000 فقط", mode="lrm"), "السعر \u200e$5,000\u200e فقط")

    def test_sentence_comma_stays_outside(self):
        for source, expected in [
            ("دفعت $5, ثم خلصت", "دفعت ⁦$5⁩, ثم خلصت"),
            ("دفعت $5 ,000 ثم", "دفعت ⁦$5⁩ ,000 ثم"),
            ("القيم 1,2 و 3", "القيم ⁦1,2⁩ و 3"),
        ]:
            with self.subTest(source=source):
                self.assertEqual(wrap(source), expected)

    def test_wrap_is_idempotent(self):
        for source, _ in _DEMO:
            with self.subTest(source=source):
                once = wrap(source)
                self.assertEqual(wrap(once), once)

    def test_strip_restores_source(self):
        for source, _ in _DEMO:
            with self.subTest(source=source):
                self.assertEqual(strip_isolates(wrap(source)), source)

    def test_check_is_clean_after_wrapping(self):
        source = "السعر $5,000.\nالمبلغ 1.000,50 يورو"
        self.assertEqual(check(wrap(source)), [])


if __name__ == "__main__":
    unittest.main()
