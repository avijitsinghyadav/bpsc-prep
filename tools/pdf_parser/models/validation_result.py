from dataclasses import dataclass, field


@dataclass
class ValidationResult:
    """
    Represents the validation result of a parsed question.
    """

    question_number: int

    is_valid: bool = True

    errors: list[str] = field(default_factory=list)