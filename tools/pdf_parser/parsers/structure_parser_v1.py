from copy import deepcopy

from core.rules import (
    SUBJECTS,
    HISTORY_CHAPTERS,
    QUESTION_PATTERN,
)

from models.parser_context import ParserContext
from models.question_block import QuestionBlock


class StructureParser:

    def __init__(self):

        self.context = ParserContext()

        self.question_blocks = []

        self.current_block = None

        self.waiting_for_topic = True

        self.last_question_number = 0

    # ---------------------------------------------------------
    # Entry Point
    # ---------------------------------------------------------

    def parse(self, document: str):

        for raw in document.splitlines():

            line = raw.strip()

            if not line:
                continue

            self.process_line(line)

        self.finish_question()

        return self.question_blocks

    # ---------------------------------------------------------
    # Process One Line
    # ---------------------------------------------------------

    def process_line(self, line: str):

        upper = line.upper()

        # -----------------------------------------------------
        # Subject
        # -----------------------------------------------------

        if upper in SUBJECTS:

            self.finish_question()

            self.context.subject = line.title()

            self.context.chapter = ""

            self.context.topic = ""

            self.waiting_for_topic = True

            print(f"\nSubject : {self.context.subject}")

            return

        # -----------------------------------------------------
        # Chapter
        # -----------------------------------------------------

        if upper in HISTORY_CHAPTERS:

            self.finish_question()

            self.context.chapter = line.title()

            self.context.topic = ""

            self.waiting_for_topic = True

            print(f"Chapter : {self.context.chapter}")

            return

        # -----------------------------------------------------
        # Question Start
        # -----------------------------------------------------

        if QUESTION_PATTERN.match(line):

            question_number = int(line.split(".", 1)[0])

            # Every numbered line starts a new question.
            # Finish the previous question (if any).
            if self.current_block:
                self.finish_question()

            self.start_question()

            self.current_block.lines.append(line)

            self.last_question_number = question_number

            self.waiting_for_topic = False

            return

        # Numbered line inside an existing question (e.g. table rows)
        if self.current_block:
            self.current_block.lines.append(line)
            return

        # -----------------------------------------------------
        # Topic
        # -----------------------------------------------------

        if self.waiting_for_topic:

            self.context.topic = line

            print(f"Topic : {line}")

            self.waiting_for_topic = False

            return

        # -----------------------------------------------------
        # Question Content
        # -----------------------------------------------------

        if self.current_block:

            self.current_block.lines.append(line)

            return

        # Ignore everything else

    # ---------------------------------------------------------
    # Start Question
    # ---------------------------------------------------------

    def start_question(self):

        self.finish_question()

        self.current_block = QuestionBlock(
            context=deepcopy(self.context)
        )

    # ---------------------------------------------------------
    # Finish Question
    # ---------------------------------------------------------

    def finish_question(self):

        if not self.current_block:
            return

        # ---------------- DEBUG ----------------

        print("\n")
        print("=" * 70)
        print("BLOCK CREATED")
        print("=" * 70)

        print(f"Subject : {self.current_block.context.subject}")
        print(f"Chapter : {self.current_block.context.chapter}")
        print(f"Topic   : {self.current_block.context.topic}")

        print("\nLINES")

        for line in self.current_block.lines:
            print(line)

        print("=" * 70)

        # ---------------------------------------

        self.question_blocks.append(self.current_block)

        self.current_block = None

        self.waiting_for_topic = True