from enum import Enum


class AnswerStatus(Enum):
    """
    Represents the status of the answer extracted from the PDF.
    """

    VALID = "VALID"
    DISPUTED = "DISPUTED"
    MISSING = "MISSING"