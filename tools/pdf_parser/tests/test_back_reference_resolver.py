"""
Regression tests for back-reference explanation resolution (Failure Mode F8).

Run with:
    pytest tests/test_back_reference_resolver.py -v

Or, in an environment without pytest installed:
    python -m unittest tests.test_back_reference_resolver -v

(Both invocations must be run with the current working directory set to
tools/pdf_parser, since the production modules import each other as
top-level packages, e.g. `from core.rules import ...`.)
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

from models.question import Question
from parsers.back_reference_resolver import resolve_back_references


def make_question(
    subject: str,
    chapter: str,
    topic: str,
    question_number: int,
    explanation: str,
) -> Question:
    return Question(
        subject=subject,
        chapter=chapter,
        topic=topic,
        question_number=question_number,
        explanation=explanation,
    )


class BackReferenceResolverTests(unittest.TestCase):
    def test_direct_back_reference_resolves_to_previous_explanation(self) -> None:
        """Q2 -> Q1 (single hop). Uses the dominant real-world wording."""
        q1 = make_question(
            "Indian History",
            "Ancient History of India",
            "Stone Age",
            1,
            "Mehrgarh is the earliest known site of agriculture in India.",
        )
        q2 = make_question(
            "Indian History",
            "Ancient History of India",
            "Stone Age",
            2,
            "See the explanation of the above question.",
        )
        questions = [q1, q2]

        resolve_back_references(questions)

        self.assertEqual(
            q2.explanation,
            "Mehrgarh is the earliest known site of agriculture in India.",
        )
        # The question actually holding the real explanation must be
        # untouched (requirement 5).
        self.assertEqual(
            q1.explanation,
            "Mehrgarh is the earliest known site of agriculture in India.",
        )

    def test_multi_level_back_reference_resolves_transitively(self) -> None:
        """Q10 -> Q9 -> Q8. Both hops must resolve to Q8's real explanation.
        Also exercises two different real-world wordings, to confirm
        detection isn't hardcoded to a single fixed string."""
        q8 = make_question(
            "Indian History",
            "Ancient History of India",
            "Indus Valley Civilization",
            8,
            "Harappa was excavated by Daya Ram Sahni in 1921.",
        )
        q9 = make_question(
            "Indian History",
            "Ancient History of India",
            "Indus Valley Civilization",
            9,
            "See the above question's explanation.",  # reordered wording
        )
        q10 = make_question(
            "Indian History",
            "Ancient History of India",
            "Indus Valley Civilization",
            10,
            "See the explanation of the above question.",  # dominant wording
        )
        questions = [q8, q9, q10]

        resolve_back_references(questions)

        self.assertEqual(
            q10.explanation,
            "Harappa was excavated by Daya Ram Sahni in 1921.",
        )
        # The intermediate hop must also end up resolved, not left as a
        # placeholder, per Stage 4: "resolve EVERY back-reference
        # explanation transitively".
        self.assertEqual(
            q9.explanation,
            "Harappa was excavated by Daya Ram Sahni in 1921.",
        )

    def test_broken_chain_at_heading_boundary_is_left_unresolved(self) -> None:
        """A back-reference whose immediately preceding question belongs to
        a DIFFERENT heading block must not be resolved across that
        boundary (Stage 4: resolution is scoped to the same heading block).
        Left as "" (the MISSING convention), never guessed."""
        previous_heading_question = make_question(
            "Indian History",
            "Ancient History of India",
            "Stone Age",
            25,
            "A real explanation from a different heading entirely.",
        )
        first_question_in_new_heading = make_question(
            "Indian History",
            "Medieval History of India",  # heading boundary crossed
            "Delhi Sultanate",
            1,
            "See the explanation of the above question.",
        )
        questions = [previous_heading_question, first_question_in_new_heading]

        resolve_back_references(questions)

        self.assertEqual(first_question_in_new_heading.explanation, "")
        # The untouched question's explanation must not change either.
        self.assertEqual(
            previous_heading_question.explanation,
            "A real explanation from a different heading entirely.",
        )

    def test_cyclic_reference_is_detected_without_infinite_recursion(self) -> None:
        """The real `_nearest_previous_index` strategy always steps to a
        strictly smaller index, so it cannot itself produce a cycle. This
        test simulates a corrupted/cyclic reference graph (0 -> 1 -> 0) by
        patching the target-lookup, to directly prove the resolver's cycle
        guard (`in_progress`) terminates safely and leaves both questions
        unresolved rather than recursing forever."""
        q0 = make_question(
            "Indian History", "Ancient History of India", "Stone Age", 1,
            "See the explanation of the above question.",
        )
        q1 = make_question(
            "Indian History", "Ancient History of India", "Stone Age", 2,
            "See the explanation of the above question.",
        )
        questions = [q0, q1]

        def cyclic_target(_questions: list[Question], index: int) -> int:
            return 1 - index  # 0 -> 1, 1 -> 0

        with patch(
            "parsers.back_reference_resolver._nearest_previous_index",
            side_effect=cyclic_target,
        ):
            resolve_back_references(questions)

        self.assertEqual(q0.explanation, "")
        self.assertEqual(q1.explanation, "")

    def test_normal_explanation_is_left_untouched(self) -> None:
        """A question with a real explanation (no back-reference at all)
        must be completely unaffected (requirement 5)."""
        question = make_question(
            "Indian Polity and Governance",
            "Constitutional Framework",
            "Fundamental Rights",
            1,
            "Patna is the capital of Bihar.",
        )
        questions = [question]

        resolve_back_references(questions)

        self.assertEqual(question.explanation, "Patna is the capital of Bihar.")


if __name__ == "__main__":
    unittest.main()
