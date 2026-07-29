from dataclasses import dataclass, field

from models.answer_status import AnswerStatus


@dataclass
class Question:
    """
    Represents a parsed multiple-choice question extracted from the PDF.
    """

    id: int = 0

    subject: str = ""
    chapter: str = ""
    topic: str = ""

    question_number: int = 0

    question: str = ""

    options: list[str] = field(default_factory=list)

    # Normalized answer (a, b, c, d, e)
    answer: str = ""

    # Status of the extracted answer.
    answer_status: AnswerStatus = AnswerStatus.MISSING

    explanation: str = ""

    # A question may appear in multiple exams.
    # We'll convert this to list[Exam] in a later refactor.
    exam: str =  ""

    image_path: str | None = None