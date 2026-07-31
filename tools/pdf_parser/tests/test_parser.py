"""
Regression tests for QuestionParser.

Currently covers Failure Mode F5 (split-line answers) plus the existing
answer formats it must not regress: normal inline answers, disputed ("*")
answers, and questions with no answer line at all.

Run with:
    pytest tests/test_parser.py -v

Or, in an environment without pytest installed:
    python -m unittest tests.test_parser -v

(Both invocations must be run with the current working directory set to
tools/pdf_parser, since the production modules import each other as
top-level packages, e.g. `from core.rules import ...`.)
"""

from __future__ import annotations

import unittest

from models.answer_status import AnswerStatus
from models.parser_context import ParserContext
from models.question_block import QuestionBlock
from parsers.question_parser import QuestionParser


def make_block(lines: list[str]) -> QuestionBlock:
    context = ParserContext(
        subject="Indian History",
        chapter="Ancient History of India",
        topic="Stone Age",
    )
    return QuestionBlock(context=context, lines=lines)


class QuestionParserAnswerTests(unittest.TestCase):
    """Answer-extraction regression tests, keyed to Failure Mode F5."""

    def setUp(self) -> None:
        self.parser = QuestionParser()

    def test_normal_inline_answer(self) -> None:
        """Baseline: "Ans. (x)" on one line must keep working (requirement 4)."""
        block = make_block(
            [
                "1. What is the capital of Bihar?",
                "(a) Gaya",
                "(b) Patna",
                "(c) Bhagalpur",
                "(d) Muzaffarpur",
                "64th B.P.S.C. (Pre) 2018",
                "Ans. (b)",
                "Patna is the capital of Bihar.",
            ]
        )

        question = self.parser.parse(block)

        self.assertEqual(question.answer, "b")
        self.assertEqual(question.answer_status, AnswerStatus.VALID)
        self.assertEqual(question.explanation, "Patna is the capital of Bihar.")

    def test_split_line_answer_with_hyphen(self) -> None:
        """Failure Mode F5: "Ans.-" on its own line, letter on the next."""
        block = make_block(
            [
                "2. Which river flows through Patna?",
                "(a) Son",
                "(b) Ganga",
                "(c) Gandak",
                "(d) Kosi",
                "64th B.P.S.C. (Pre) 2018",
                "Ans.-",
                "(b)",
                "The Ganga river flows through Patna.",
            ]
        )

        question = self.parser.parse(block)

        self.assertEqual(question.answer, "b")
        self.assertEqual(question.answer_status, AnswerStatus.VALID)
        # The split-off answer line must NOT leak into the explanation.
        self.assertEqual(
            question.explanation, "The Ganga river flows through Patna."
        )
        self.assertNotIn("(b)", question.explanation)

    def test_split_line_answer_without_hyphen(self) -> None:
        """Failure Mode F5: plain "Ans." on its own line, letter on the next."""
        block = make_block(
            [
                "3. Who built the Grand Trunk Road?",
                "(a) Ashoka",
                "(b) Sher Shah Suri",
                "(c) Akbar",
                "(d) Chandragupta Maurya",
                "64th B.P.S.C. (Pre) 2018",
                "Ans.",
                "(b)",
                "Sher Shah Suri built the Grand Trunk Road.",
            ]
        )

        question = self.parser.parse(block)

        self.assertEqual(question.answer, "b")
        self.assertEqual(question.answer_status, AnswerStatus.VALID)
        self.assertEqual(
            question.explanation, "Sher Shah Suri built the Grand Trunk Road."
        )
        self.assertNotIn("(b)", question.explanation)

    def test_disputed_answer_inline(self) -> None:
        """Existing "(*)" handling must not regress (requirement 5)."""
        block = make_block(
            [
                "4. Which of the following statements is correct?",
                "(a) Statement I",
                "(b) Statement II",
                "(c) Statement III",
                "(d) Statement IV",
                "64th B.P.S.C. (Pre) 2018",
                "Ans. (*)",
                "The correct answer is disputed among sources.",
            ]
        )

        question = self.parser.parse(block)

        self.assertEqual(question.answer, "")
        self.assertEqual(question.answer_status, AnswerStatus.DISPUTED)
        self.assertEqual(
            question.explanation,
            "The correct answer is disputed among sources.",
        )

    def test_disputed_answer_split_line(self) -> None:
        """The disputed marker can also appear on a split-off line."""
        block = make_block(
            [
                "7. Which of the following statements is correct?",
                "(a) Statement I",
                "(b) Statement II",
                "(c) Statement III",
                "(d) Statement IV",
                "64th B.P.S.C. (Pre) 2018",
                "Ans.-",
                "(*)",
                "The correct answer is disputed among sources.",
            ]
        )

        question = self.parser.parse(block)

        self.assertEqual(question.answer, "")
        self.assertEqual(question.answer_status, AnswerStatus.DISPUTED)
        self.assertEqual(
            question.explanation,
            "The correct answer is disputed among sources.",
        )

    def test_missing_answer(self) -> None:
        """No "Ans." line at all must still leave answer_status MISSING
        (requirement 4) rather than misfiring on the split-line handling."""
        block = make_block(
            [
                "6. Which is the largest state in India by area?",
                "(a) Bihar",
                "(b) Rajasthan",
                "(c) Uttar Pradesh",
                "(d) Madhya Pradesh",
                "64th B.P.S.C. (Pre) 2018",
                "Rajasthan is the largest state in India by area.",
            ]
        )

        question = self.parser.parse(block)

        self.assertEqual(question.answer, "")
        self.assertEqual(question.answer_status, AnswerStatus.MISSING)
        self.assertEqual(
            question.explanation,
            "Rajasthan is the largest state in India by area.",
        )

    def test_ans_followed_by_option_letter_with_trailing_text_is_missing(
        self,
    ) -> None:
        """"Ans." followed by a line that is NOT a bare option letter (it
        starts with "(a)" but continues with prose) must not be misread as
        a split-line answer. answer_status stays MISSING and the line is
        left untouched for the explanation."""
        block = make_block(
            [
                "8. Consider the following statement.",
                "(a) Statement I",
                "(b) Statement II",
                "(c) Statement III",
                "(d) Statement IV",
                "64th B.P.S.C. (Pre) 2018",
                "Ans.",
                "(a) because this statement is true.",
            ]
        )

        question = self.parser.parse(block)

        self.assertEqual(question.answer, "")
        self.assertEqual(question.answer_status, AnswerStatus.MISSING)
        self.assertEqual(
            question.explanation,
            "(a) because this statement is true.",
        )

    def test_ans_followed_by_plain_explanation_is_missing(self) -> None:
        """"Ans." followed by ordinary explanation prose (no option letter
        at all) must not be misread as a split-line answer. answer_status
        stays MISSING and the explanation is left untouched."""
        block = make_block(
            [
                "9. Consider the following statement.",
                "(a) Statement I",
                "(b) Statement II",
                "(c) Statement III",
                "(d) Statement IV",
                "64th B.P.S.C. (Pre) 2018",
                "Ans.",
                "Some explanation text.",
            ]
        )

        question = self.parser.parse(block)

        self.assertEqual(question.answer, "")
        self.assertEqual(question.answer_status, AnswerStatus.MISSING)
        self.assertEqual(question.explanation, "Some explanation text.")


if __name__ == "__main__":
    unittest.main()
