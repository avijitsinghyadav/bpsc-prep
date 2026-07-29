from dataclasses import dataclass


@dataclass
class ParserState:
    """
    Maintains the current parsing position while processing
    a QuestionBlock.
    """

    lines: list[str]
    index: int = 0