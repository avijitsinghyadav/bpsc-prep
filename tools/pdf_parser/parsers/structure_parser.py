from copy import deepcopy
import re

from core.rules import (
    SUBJECTS,
    QUESTION_PATTERN,
    ANSWER_PATTERN,
    EXAM_PATTERN,
    OPTION_PATTERN,
)

from models.parser_context import ParserContext
from models.question_block import QuestionBlock


class StructureParser:

    DEBUG = False

    def __init__(self):

        self.context = ParserContext()

        self.question_blocks = []

        self.current_block = None

        # Handles:
        #
        # 37.
        # What is...
        #
        self.pending_question = False
        self.pending_question_number = None

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------

    def debug(self, *args):

        if self.DEBUG:
            print(*args)

    def is_subject(self, line: str) -> bool:

        return line.upper() in SUBJECTS

    def is_question_start(self, line: str) -> bool:
        return bool(re.match(r"^\d+\.\s*$", line)
        or re.match(r"^\d+\.\s+\S", line)

    )

    def is_question_number_only(self, line: str) -> bool:

        return bool(re.match(r"^\d+\.\s*$", line))

    def is_exam_line(self, line: str) -> bool:

        return bool(EXAM_PATTERN.search(line))

    def is_answer_line(self, line: str) -> bool:

        return bool(ANSWER_PATTERN.match(line))

    def is_option(self, line: str) -> bool:

        return bool(OPTION_PATTERN.match(line))

    def is_heading(self, line: str) -> bool:

        if not line:
            return False

        if self.is_subject(line):
            return False

        if self.is_question_start(line):
            return False

        if self.is_option(line):
            return False

        if self.is_exam_line(line):
            return False

        if self.is_answer_line(line):
            return False

        if len(line) > 80:
            return False

        if line.endswith("."):
            return False

        letters = sum(ch.isalpha() for ch in line)

        if letters < 3:
            return False

        words = line.split()

        if len(words) > 8:
            return False

        uppercase = sum(
            word.isupper()
            for word in words
        )

        titlecase = sum(
            word[:1].isupper()
            for word in words
        )

        return (
            uppercase == len(words)
            or titlecase >= len(words) * 0.6
        )

    def set_heading(self, line: str):

        if not self.context.chapter:

            self.context.chapter = line
            self.context.topic = ""

            self.debug(f"Chapter : {line}")

            return

        self.context.topic = line

        self.debug(f"Topic : {line}")

        # ---------------------------------------------------------
    # Process One Line
    # ---------------------------------------------------------

    def process_line(self, line: str):

        # -----------------------------------------------------
        # Previous line was only:
        #
        # 37.
        #
        # Current line becomes the first line of the question.
        # -----------------------------------------------------

        if self.pending_question:

            self.start_question()

            self.current_block.lines.append(self.pending_question_number)
            self.current_block.lines.append(line)

            self.pending_question = False
            self.pending_question_number = None

            return

        # -----------------------------------------------------
        # Subject
        # -----------------------------------------------------

        if self.is_subject(line):

            self.finish_question()

            self.context.subject = line.title()
            self.context.chapter = ""
            self.context.topic = ""

            self.debug(f"\nSubject : {self.context.subject}")

            return

        # -----------------------------------------------------
        # Number only
        #
        # Example:
        #
        # 37.
        # What is latitude?
        # -----------------------------------------------------

        if self.is_question_number_only(line):


            self.finish_question()

            self.pending_question = True
            self.pending_question_number = line

            return

        # -----------------------------------------------------
        # Normal question
        #
        # Example:
        #
        # 37. What is latitude?
        # -----------------------------------------------------

        if self.is_question_start(line):

            self.finish_question()

            self.start_question()

            self.current_block.lines.append(line)

            return

        # -----------------------------------------------------
        # Heading
        #
        # Any heading outside a question becomes either:
        #
        # Chapter
        # Topic
        # -----------------------------------------------------

        if self.current_block is None:

            if self.current_block is None and self.is_heading(line):

                # Ignore section headings (ALL CAPS)
                if line.isupper():
                    self.debug(f"Section : {line}")
                    return

                self.context.chapter = line
                self.context.topic = ""

                self.debug(f"Chapter : {line}")

                return

        # -----------------------------------------------------
        # Inside question
        # -----------------------------------------------------

        if self.current_block:

            # Ignore duplicated blank lines

            if (
                self.current_block.lines
                and self.current_block.lines[-1] == line
            ):
                return

            self.current_block.lines.append(line)

            return

        # -----------------------------------------------------
        # Ignore everything else
        # -----------------------------------------------------

        return
        # ---------------------------------------------------------
    # Parse
    # ---------------------------------------------------------

    def parse(self, document: str):

        self.question_blocks = []
        self.current_block = None
        self.pending_question = False

        self.context = ParserContext()

        lines = [
            line.strip()
            for line in document.splitlines()
            if line.strip()
        ]

        self.process_lines(lines)

        self.finish_question()

        return self.question_blocks

        # ---------------------------------------------------------
    # Process Complete Document
    # ---------------------------------------------------------

    def process_lines(self, lines):

        i = 0

        while i < len(lines):

            line = lines[i]

            next_line = lines[i + 1] if i + 1 < len(lines) else ""

            next2 = lines[i + 2] if i + 2 < len(lines) else ""

            # -----------------------------------------------
            # Subject
            # -----------------------------------------------

            if self.is_subject(line):

                self.finish_question()

                self.context.subject = line.title()
                self.context.chapter = ""
                self.context.topic = ""

                i += 1
                continue

            # -----------------------------------------------
            # Two-line heading
            #
            # Development of Education In
            # Modern India
            # 1.
            # -----------------------------------------------

            if (
                self.is_heading(line)
                and self.is_heading(next_line)
                and self.is_question_start(next2)
            ):

                heading = f"{line} {next_line}"

                self.set_heading(heading)

                i += 2
                continue

            # -----------------------------------------------
            # Single-line heading
            #
            # Longitude
            # 37.
            # -----------------------------------------------

            if (
                self.is_heading(line)
                and self.is_question_start(next_line)
            ):

                self.set_heading(line)

                i += 1
                continue

            # -----------------------------------------------
            # Fallback
            # -----------------------------------------------

            self.process_line(line)

            i += 1

    # ---------------------------------------------------------
    # Start Question
    # ---------------------------------------------------------

    def start_question(self):

        if self.current_block is not None:
            self.finish_question()

        self.current_block = QuestionBlock(
            context=deepcopy(self.context)
        )

    # ---------------------------------------------------------
    # Finish Question
    # ---------------------------------------------------------

    def finish_question(self):

        if self.current_block is None:
            return

        # Remove empty lines

        self.current_block.lines = [
            line.strip()
            for line in self.current_block.lines
            if line.strip()
        ]

        if not self.current_block.lines:

            self.current_block = None
            return

        self.debug()
        self.debug("=" * 70)
        self.debug("BLOCK CREATED")
        self.debug("=" * 70)
        self.debug(f"Subject : {self.current_block.context.subject}")
        self.debug(f"Chapter : {self.current_block.context.chapter}")
        self.debug(f"Topic   : {self.current_block.context.topic}")
        self.debug()

        for line in self.current_block.lines:
            self.debug(line)

        self.debug("=" * 70)


        if self.current_block.lines:

            first = self.current_block.lines[0]

            if first.startswith("2.") or first.startswith("3.") or first.startswith("2019."):
                print("\n" + "=" * 80)
                print("QUESTION BLOCK")
                print("=" * 80)

                for i, line in enumerate(self.current_block.lines):
                    print(f"{i:02d}: {repr(line)}")

                print("=" * 80)

        self.question_blocks.append(self.current_block)

        self.current_block = None