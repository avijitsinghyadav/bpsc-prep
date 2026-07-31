"""
Regression tests for Failure Mode F2 (internal numbered statements inside a
question's stem being mis-detected as new question starts) in
`parsers/structure_parser.py`.

The two statement-based questions below are real questions from
`input/BPSC_PYQ_2026.pdf`, reproduced here in their clean (un-corrupted) form
-- the corrupted variants seen during verification also had unrelated
watermark-character injection (Failure Mode F1) mixed in, which is a
separate, already out-of-scope issue; these fixtures isolate just the F2
segmentation bug so the test failure signal stays unambiguous.

Run with:
    pytest tests/test_structure_parser.py -v

Or, in an environment without pytest installed:
    python -m unittest tests.test_structure_parser -v

(Both invocations must be run with the current working directory set to
tools/pdf_parser, since the production modules import each other as
top-level packages, e.g. `from core.rules import ...`.)
"""

from __future__ import annotations

import unittest

from parsers.structure_parser import StructureParser


# Real question (William Bentinck / social reforms), 4 internal statements.
# Source: input/BPSC_PYQ_2026.pdf, "Modern History of India" section.
WILLIAM_BENTINCK_QUESTION = "\n".join(
    [
        "9. Which of the following social reforms were started by",
        "William Bentinck?",
        "1. Abolition of Sati Pratha",
        "2. Abolition of slavery",
        "3. Removal of the provision of disqualification due to",
        "religious conversion",
        "4. Suppression of organized gangs of thugs",
        "Select the correct answer from the code given below-",
        "(a) 1 and 2 only (b) Only 1, 3 and 4",
        "(c) Only 1, 2 and 4 (d) Only 1, 2, 3 and 4",
        "(e) None of the above",
        "67th B.P.S.C. (Pre) (Re-Exam.) 2017",
        "Ans. (c)",
        "Lord William Bentinck became the Governor-General",
        "in 1828. In 1829, he declared Sati a crime and abolished it.",
    ]
)

# Real question (reasons for the failure of the Revolt of 1857), 3 internal
# statements. Source: input/BPSC_PYQ_2026.pdf, "Modern History of India"
# section.
REVOLT_OF_1857_QUESTION = "\n".join(
    [
        "14. Which of the following were the reasons for the failure",
        "of the Revolt of 1857?",
        "1. The military superiority of the British",
        "2. The rebels did not have a unified programme and",
        "ideology",
        "3. There was a lack of support from all the sections",
        "of society",
        "Select the correct answer using the codes given below.",
        "(a) Only 1 and 2",
        "(b) Only 2 and 3",
        "(c) All of the above",
        "(d) None of the above",
        "69th B.P.S.C. (Pre) 2023",
        "Ans. (c)",
        "See the explanation of the above question.",
    ]
)

NEXT_NORMAL_QUESTION = "\n".join(
    [
        "10. What is the capital of Bihar?",
        "(a) Gaya (b) Patna",
        "(c) Bhagalpur (d) Muzaffarpur",
        "64th B.P.S.C. (Pre) 2018",
        "Ans. (b)",
        "Patna is the capital of Bihar.",
    ]
)


class StatementBasedQuestionsStayAsOneBlockTests(unittest.TestCase):
    """Failure Mode F2: internal numbered statements must not split a
    statement-based question into multiple zero-option fragments."""

    def test_william_bentinck_question_produces_exactly_one_block(self) -> None:
        blocks = StructureParser().parse(WILLIAM_BENTINCK_QUESTION)

        self.assertEqual(len(blocks), 1)

    def test_william_bentinck_block_retains_every_internal_statement(self) -> None:
        blocks = StructureParser().parse(WILLIAM_BENTINCK_QUESTION)
        lines = blocks[0].lines

        self.assertTrue(any("Abolition of Sati Pratha" in l for l in lines))
        self.assertTrue(any("Abolition of slavery" in l for l in lines))
        self.assertTrue(
            any("disqualification due to" in l for l in lines)
        )
        self.assertTrue(
            any("Suppression of organized gangs of thugs" in l for l in lines)
        )

    def test_william_bentinck_block_reaches_its_real_options_and_answer(self) -> None:
        blocks = StructureParser().parse(WILLIAM_BENTINCK_QUESTION)
        lines = blocks[0].lines

        self.assertTrue(any(l.startswith("(a)") for l in lines))
        self.assertTrue(any(l.startswith("Ans.") for l in lines))
        self.assertTrue(
            any("Lord William Bentinck became the Governor-General" in l for l in lines)
        )

    def test_revolt_of_1857_question_produces_exactly_one_block(self) -> None:
        blocks = StructureParser().parse(REVOLT_OF_1857_QUESTION)

        self.assertEqual(len(blocks), 1)

    def test_revolt_of_1857_block_retains_every_internal_statement(self) -> None:
        blocks = StructureParser().parse(REVOLT_OF_1857_QUESTION)
        lines = blocks[0].lines

        self.assertTrue(
            any("military superiority of the British" in l for l in lines)
        )
        self.assertTrue(
            any("rebels did not have a unified programme" in l for l in lines)
        )
        self.assertTrue(
            any("lack of support from all the sections" in l for l in lines)
        )

    def test_zero_option_pseudo_questions_are_not_created(self) -> None:
        """Requirement 2: no block in the parsed output should have zero
        options once it reaches its answer/explanation content -- this is
        the concrete, measurable form of "no zero-option pseudo-questions"
        at the StructureParser level (option lines present in the block's
        raw text)."""
        for fixture in (WILLIAM_BENTINCK_QUESTION, REVOLT_OF_1857_QUESTION):
            with self.subTest(fixture=fixture.splitlines()[0]):
                blocks = StructureParser().parse(fixture)
                self.assertEqual(len(blocks), 1)
                option_lines = [
                    l for l in blocks[0].lines if l.startswith(("(a)", "(b)"))
                ]
                self.assertTrue(option_lines)


class ExistingQuestionSplittingIsPreservedTests(unittest.TestCase):
    """Requirement 3: normal questions (the overwhelming majority of the
    corpus) must keep splitting into separate blocks exactly as before."""

    def test_two_plain_questions_produce_two_separate_blocks(self) -> None:
        document = "\n".join(
            [
                "1. What is the capital of Bihar?",
                "(a) Gaya (b) Patna",
                "(c) Bhagalpur (d) Muzaffarpur",
                "64th B.P.S.C. (Pre) 2018",
                "Ans. (b)",
                "Patna is the capital of Bihar.",
                "2. Which river flows through Patna?",
                "(a) Son (b) Ganga",
                "(c) Gandak (d) Kosi",
                "64th B.P.S.C. (Pre) 2018",
                "Ans. (b)",
                "The Ganga river flows through Patna.",
            ]
        )

        blocks = StructureParser().parse(document)

        self.assertEqual(len(blocks), 2)
        self.assertTrue(blocks[0].lines[0].startswith("1."))
        self.assertTrue(blocks[1].lines[0].startswith("2."))

    def test_statement_question_followed_by_a_normal_question_gives_two_blocks(
        self,
    ) -> None:
        """Once a statement-based question reaches its real options, the
        NEXT numbered line must still correctly start a brand new block --
        proves the fix only suppresses splitting before options are seen,
        not permanently."""
        document = WILLIAM_BENTINCK_QUESTION + "\n" + NEXT_NORMAL_QUESTION

        blocks = StructureParser().parse(document)

        self.assertEqual(len(blocks), 2)
        self.assertTrue(blocks[0].lines[0].startswith("9."))
        self.assertTrue(blocks[1].lines[0].startswith("10."))
        self.assertTrue(
            any("capital of Bihar" in l for l in blocks[1].lines)
        )

    def test_split_number_only_question_start_still_works(self) -> None:
        """The pre-existing "37.\nWhat is..." split-line question-start
        mechanism (unrelated to F2) must still work when there is no
        question already in progress."""
        document = "\n".join(
            [
                "37.",
                "What is latitude?",
                "(a) A north-south line (b) An east-west line",
                "(c) A vertical line (d) A diagonal line",
                "Ans. (b)",
                "Latitude lines run east-west.",
            ]
        )

        blocks = StructureParser().parse(document)

        self.assertEqual(len(blocks), 1)
        self.assertTrue(blocks[0].lines[0].startswith("37."))


if __name__ == "__main__":
    unittest.main()
