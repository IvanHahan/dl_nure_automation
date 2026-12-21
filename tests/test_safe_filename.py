"""Tests for download filename sanitizing."""

from __future__ import annotations

import unittest

from nure_dl.service import safe_filename, safe_name


class SafeFilenameTests(unittest.TestCase):
    def test_keeps_extension_when_truncating(self) -> None:
        long_name = (
            "ЗВІТ з лабораторної роботи №4 з дисципліни "
            "«Технології проєктування комп'ютерних систем» "
            "Виконав_ ст. гр. КІУКІ-24-3 Суліменко Раміль.docx"
        )
        out = safe_filename(long_name)
        self.assertTrue(out.endswith(".docx"))
        self.assertLessEqual(len(out), 120)
        self.assertFalse(out[: -len(".docx")].endswith((" ", ".")))

    def test_truncated_names_that_share_a_prefix_stay_distinct(self) -> None:
        prefix = "A" * 130
        first = safe_filename(prefix + "-one.docx")
        second = safe_filename(prefix + "-two.docx")
        self.assertNotEqual(first, second)
        self.assertTrue(first.endswith(".docx"))
        self.assertTrue(second.endswith(".docx"))
        self.assertLessEqual(len(first), 120)
        self.assertLessEqual(len(second), 120)

    def test_strips_trailing_space_before_extension(self) -> None:
        self.assertEqual(safe_filename("Звіт .docx"), "Звіт.docx")

    def test_safe_name_still_truncates_without_extension_bias(self) -> None:
        self.assertEqual(len(safe_name("a" * 200)), 120)


if __name__ == "__main__":
    unittest.main()
