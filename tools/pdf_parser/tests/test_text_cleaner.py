"""
Regression tests for Stage-1 header/footer noise removal (core/text_cleaner.py,
core/rules.py HEADER_PATTERNS).

Covers the wrapped watermark/footer leakage patterns added after the F8
verification report identified them as the dominant cause (91.7% of unresolved
back-references) of false heading-boundary detection: a leaked fragment gets
misread as a chapter/topic line, which then breaks heading-based scoping for
everything downstream (back-reference resolution, local numbering, etc.).

Run with:
    pytest tests/test_text_cleaner.py -v

Or, in an environment without pytest installed:
    python -m unittest tests.test_text_cleaner -v

(Both invocations must be run with the current working directory set to
tools/pdf_parser, since the production modules import each other as
top-level packages, e.g. `from core.rules import ...`.)
"""

from __future__ import annotations

import unittest

from core.text_cleaner import TextCleaner


class WrappedWatermarkFragmentTests(unittest.TestCase):
    """The fixed header 'CLICK HERE - JOIN @APNAPDFS' is confirmed (680
    occurrences in a full-corpus run) to split at the column boundary,
    leaving a line like 'OIN @APNAPDFS' that the pre-existing
    'Join @Apnapdfs' pattern does not catch, because it doesn't start with
    'Join'."""

    def setUp(self) -> None:
        self.cleaner = TextCleaner()

    def test_strips_the_confirmed_real_world_fragment(self) -> None:
        self.assertEqual(self.cleaner.clean("OIN @APNAPDFS"), "")

    def test_strips_fragment_case_insensitively(self) -> None:
        self.assertEqual(self.cleaner.clean("oin @apnapdfs"), "")

    def test_strips_fragment_with_extra_whitespace_around_at_sign(self) -> None:
        self.assertEqual(self.cleaner.clean("OIN @ APNAPDFS"), "")

    def test_still_strips_the_original_unwrapped_form(self) -> None:
        """Regression guard: the new pattern must not interfere with the
        original 'Join @Apnapdfs' pattern still matching the unsplit form."""
        self.assertEqual(self.cleaner.clean("Join @Apnapdfs"), "")

    def test_still_strips_the_click_here_prefix_fragment(self) -> None:
        """The other half of the same split header line."""
        self.assertEqual(self.cleaner.clean("CLICK HERE - J"), "")


class WrappedFooterFragmentTests(unittest.TestCase):
    """The fixed footer 'B.P.S.C. Preview  (<page>)  General Studies'
    sometimes leaves only the page-number-plus-label tail, e.g.
    '47) General Studies', which the pre-existing 'General Studies' pattern
    does not catch because it doesn't start with 'General Studies'."""

    def setUp(self) -> None:
        self.cleaner = TextCleaner()

    def test_strips_page_number_general_studies_tail(self) -> None:
        self.assertEqual(self.cleaner.clean("47) General Studies"), "")

    def test_strips_parenthesized_page_number_variant(self) -> None:
        self.assertEqual(self.cleaner.clean("(47) General Studies"), "")

    def test_strips_across_different_page_numbers(self) -> None:
        for page in ("1", "10", "59", "78", "68"):
            with self.subTest(page=page):
                self.assertEqual(
                    self.cleaner.clean(f"{page}) General Studies"), ""
                )

    def test_still_strips_the_bare_original_form(self) -> None:
        """Regression guard: the original 'General Studies' pattern (no
        number prefix) must still work."""
        self.assertEqual(self.cleaner.clean("General Studies"), "")


class LegitimateHeadingsAreNotWeakenedTests(unittest.TestCase):
    """Requirement 2: the new patterns must not remove real content. These
    are all real chapter/topic/question lines seen in the source PDF."""

    def setUp(self) -> None:
        self.cleaner = TextCleaner()

    def test_real_topic_heading_survives(self) -> None:
        self.assertEqual(
            self.cleaner.clean("Vikramshila University in Bihar :"),
            "Vikramshila University in Bihar :",
        )

    def test_real_chapter_heading_survives(self) -> None:
        self.assertEqual(
            self.cleaner.clean("Ancient History of India"),
            "Ancient History of India",
        )

    def test_real_question_stem_survives(self) -> None:
        self.assertEqual(
            self.cleaner.clean("The founder of Vikramashila Education Center is -"),
            "The founder of Vikramashila Education Center is -",
        )

    def test_digit_prefixed_line_that_is_not_the_footer_survives(self) -> None:
        """A line that starts with a parenthesized number but is NOT the
        'General Studies' footer must not be caught by the new pattern --
        proves the pattern is specific to the footer label, not to
        'a number in parentheses' generally."""
        self.assertEqual(
            self.cleaner.clean("(1857) Revolt in Bihar"),
            "(1857) Revolt in Bihar",
        )

    def test_numbered_list_style_heading_survives(self) -> None:
        """A heading-like line that happens to start with digits followed by
        ')' but with unrelated text must survive."""
        self.assertEqual(
            self.cleaner.clean("47) Bihar Renaissance Movement"),
            "47) Bihar Renaissance Movement",
        )

    def test_multi_line_block_keeps_real_lines_and_drops_only_noise(self) -> None:
        """Mirrors real usage: DocumentBuilder passes a whole block's text
        (potentially several lines) to `clean()` in one call."""
        block_text = (
            "CLICK HERE - J\n"
            "Vikramshila University in Bihar :\n"
            "1. Vikramshila University was established by whom?\n"
            "OIN @APNAPDFS\n"
            "(a) Gopal\n"
            "47) General Studies\n"
            "Ans. (b)"
        )

        cleaned = self.cleaner.clean(block_text)
        cleaned_lines = cleaned.splitlines()

        self.assertNotIn("CLICK HERE - J", cleaned_lines)
        self.assertNotIn("OIN @APNAPDFS", cleaned_lines)
        self.assertNotIn("47) General Studies", cleaned_lines)

        self.assertIn("Vikramshila University in Bihar :", cleaned_lines)
        self.assertIn("1. Vikramshila University was established by whom?", cleaned_lines)
        self.assertIn("(a) Gopal", cleaned_lines)
        self.assertIn("Ans. (b)", cleaned_lines)


if __name__ == "__main__":
    unittest.main()
