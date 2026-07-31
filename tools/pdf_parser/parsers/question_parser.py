from core.rules import (
    ANSWER_OPTION_PATTERN,
    ANSWER_PATTERN,
    EXAM_PATTERN,
    OPTION_PATTERN,
    OPTION_PREFIX_PATTERN,
    OPTION_SPLIT_PATTERN,
    QUESTION_NUMBER_PATTERN,
    SPLIT_ANSWER_DISPUTED_PATTERN,
    SPLIT_ANSWER_OPTION_PATTERN,
)

from models.answer_status import AnswerStatus
from models.parser_state import ParserState
from models.question import Question
from models.question_block import QuestionBlock


class QuestionParser:
    """
    Parses a QuestionBlock into a normalized Question object.
    """

    def parse(self, block: QuestionBlock) -> Question:
        """
        Parse a question block into a Question model.
        """
        question = Question(
            subject=block.context.subject,
            chapter=block.context.chapter,
            topic=block.context.topic,
        )

        state = ParserState(lines=block.lines)

        if block.lines and block.lines[0].startswith("5."):
            print("\n" + "=" * 80)
            print("RAW QUESTION BLOCK")
            print("=" * 80)
            print("Subject :", block.context.subject)
            print("Chapter :", block.context.chapter)
            print()

            for line in block.lines:
                print(repr(line))

            print("=" * 80)

        # ---------- DEBUG ----------

        if (
            block.context.subject == "Indian History"
            and block.lines
            and block.lines[0].startswith("5.")
        ):
            print("\n" + "=" * 80)
            print("RAW BLOCK")
            print("=" * 80)

            for i, line in enumerate(block.lines):
                print(f"{i:02d}: {repr(line)}")

            print("=" * 80)

        # ---------------------------

        self.parse_number(question, state)
        self.parse_question(question, state)
        self.parse_options(question, state)
        self.parse_exam(question, state)
        self.parse_answer(question, state)
        self.parse_explanation(question, state)

        return question

    # ---------------------------------------------------------
    # Question Number
    # ---------------------------------------------------------

    def parse_number(self, question: Question, state: ParserState) -> None:
        """
        Extract the question number and remove it from the first line.
        """
        if not state.lines:
            return

        first_line = state.lines[0]
        match = QUESTION_NUMBER_PATTERN.match(first_line)

        if not match:
            return

        question.question_number = int(match.group(1))
        state.lines[0] = first_line[match.end():].strip()

    # ---------------------------------------------------------
    # Question
    # ---------------------------------------------------------

    def parse_question(self, question: Question, state: ParserState) -> None:
        """
        Extract the question statement.
        """
        question_lines: list[str] = []

        while state.index < len(state.lines):
            line = state.lines[state.index]

            if OPTION_PATTERN.match(line):
                break

            question_lines.append(line)
            state.index += 1

        question.question = " ".join(question_lines).strip()

    # ---------------------------------------------------------
    # Options
    # ---------------------------------------------------------

    def parse_options(self, question: Question, state: ParserState) -> None:
        """
        Extract all answer options.

        Handles:
        - One option per line
        - Multiple options on the same line
        """

        while state.index < len(state.lines):

            line = state.lines[state.index]

            if EXAM_PATTERN.search(line):
                break

            if ANSWER_PATTERN.match(line):
                break

            if OPTION_PATTERN.match(line):

                # Split line wherever a new option begins.
                option_parts = [
                    part.strip()
                    for part in OPTION_SPLIT_PATTERN.split(line)
                    if part.strip()
                ]

                for part in option_parts:
                    option = OPTION_PREFIX_PATTERN.sub("", part).strip()
                    question.options.append(option)

            state.index += 1

    # ---------------------------------------------------------
    # Exam
    # ---------------------------------------------------------

    def parse_exam(self, question: Question, state: ParserState) -> None:
        """
        Extract one or more exam references.
        """
        exams: list[str] = []

        while state.index < len(state.lines):
            line = state.lines[state.index]

            if not EXAM_PATTERN.search(line):
                break

            exams.append(line.strip())
            state.index += 1

        question.exam = " | ".join(exams)

    # ---------------------------------------------------------
    # Answer
    # ---------------------------------------------------------

    def parse_answer(self, question: Question, state: ParserState) -> None:
        """
        Extract the normalized answer.

        Handles both:
        - Inline answers, e.g. "Ans. (a)", "Ans (b)", "Ans. (*)"
        - Split-line answers (Failure Mode F5), e.g. "Ans." / "Ans.-" on its
          own line with the option letter (or "(*)") on the next line.
        """
        if state.index >= len(state.lines):
            return

        line = state.lines[state.index]

        if not ANSWER_PATTERN.match(line):
            return

        if "(*)" in line:
            question.answer_status = AnswerStatus.DISPUTED
            state.index += 1
            return

        match = ANSWER_OPTION_PATTERN.search(line)

        if match:
            question.answer = match.group(1).lower()
            question.answer_status = AnswerStatus.VALID
            state.index += 1
            return

        # No option letter on the "Ans." line itself. Consume this line
        # regardless of what follows, so it can never leak into the
        # explanation (requirement: the answer line must not be included in
        # the explanation), then look at the very next line for the
        # split-off option letter or disputed marker.
        state.index += 1

        if state.index >= len(state.lines):
            return

        next_line = state.lines[state.index].strip()

        if SPLIT_ANSWER_DISPUTED_PATTERN.match(next_line):
            question.answer_status = AnswerStatus.DISPUTED
            state.index += 1
            return

        next_match = SPLIT_ANSWER_OPTION_PATTERN.match(next_line)

        if next_match:
            question.answer = next_match.group(1).lower()
            question.answer_status = AnswerStatus.VALID
            state.index += 1
            return

        # Next line isn't a bare option letter or disputed marker — leave
        # answer_status at its default (MISSING) rather than guessing, and
        # do not consume the next line; it belongs to the explanation.

    # ---------------------------------------------------------
    # Explanation
    # ---------------------------------------------------------

    def parse_explanation(self, question: Question, state: ParserState) -> None:
        """
        Extract the explanation.
        """
        explanation: list[str] = []

        while state.index < len(state.lines):
            explanation.append(state.lines[state.index])
            state.index += 1

        question.explanation = "\n".join(explanation).strip()