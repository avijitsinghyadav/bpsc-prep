from models.answer_status import AnswerStatus
from models.question import Question
from models.validation_result import ValidationResult


class QuestionValidator:
    """
    Validates a parsed question.
    """

    def validate(self, question: Question) -> ValidationResult:

        result = ValidationResult(question.question_number)

        # -------------------------
        # Question
        # -------------------------

        if not question.question.strip():
            result.errors.append("Missing Question")

        # -------------------------
        # Options
        # -------------------------

        if len(question.options) < 4:
            result.errors.append(
                f"Only {len(question.options)} options found"
            )

        # -------------------------
        # Answer
        # -------------------------

        if question.answer_status == AnswerStatus.MISSING:
            result.errors.append("Missing Answer")

        # DISPUTED questions are considered valid.

        # -------------------------
        # Explanation
        # -------------------------

        if not question.explanation.strip():
            result.errors.append("Missing Explanation")

        result.is_valid = len(result.errors) == 0

        return result