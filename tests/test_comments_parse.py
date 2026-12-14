"""Unit tests for Moodle comment page parsing and text normalization."""

from __future__ import annotations

import unittest
from pathlib import Path

from nure_dl.comments import (
    _normalize_plain_comment,
    _normalize_rendered_comment,
    _viewer_userid_from_html,
)

_FIXTURES = Path(__file__).resolve().parent / "fixtures"


class ViewerUserIdTests(unittest.TestCase):
    def test_parses_moodle_camelcase_userid_from_fixture(self) -> None:
        html = (_FIXTURES / "moodle_assign_grade_mcfg.html").read_text(encoding="utf-8")
        self.assertEqual(_viewer_userid_from_html(html), "4242")

    def test_falls_back_to_legacy_lowercase_userid(self) -> None:
        html = 'M.cfg = {"wwwroot":"https://x","userid":99,"sitename":"y"};'
        self.assertEqual(_viewer_userid_from_html(html), "99")

    def test_prefers_camelcase_when_both_present(self) -> None:
        html = 'M.cfg = {"userid":1,"userId":4242};'
        self.assertEqual(_viewer_userid_from_html(html), "4242")


class CommentNormalizeTests(unittest.TestCase):
    def test_plain_keeps_literal_angle_brackets(self) -> None:
        plain = "use a < b && c > d"
        rendered = "<div class='text'>use a &lt; b &amp;&amp; c &gt; d</div>"
        self.assertEqual(
            _normalize_plain_comment(plain),
            _normalize_rendered_comment(rendered),
        )
        self.assertEqual(_normalize_plain_comment(plain), "use a < b && c > d")

    def test_rendered_strips_html_tags_only(self) -> None:
        rendered = "<p>Hello&nbsp;<strong>world</strong></p>"
        self.assertEqual(_normalize_rendered_comment(rendered), "hello world")

    def test_inline_markup_keeps_punctuation_tight(self) -> None:
        plain = "see https://example.org/test."
        rendered = (
            '<div class="text">see '
            '<a href="https://example.org/test">https://example.org/test</a>.'
            "</div>"
        )
        self.assertEqual(
            _normalize_plain_comment(plain),
            _normalize_rendered_comment(rendered),
        )
        self.assertEqual(
            _normalize_rendered_comment(rendered),
            "see https://example.org/test.",
        )

    def test_block_boundaries_still_separate(self) -> None:
        rendered = "<p>First</p><p>Second</p>"
        self.assertEqual(_normalize_rendered_comment(rendered), "first second")


if __name__ == "__main__":
    unittest.main()
