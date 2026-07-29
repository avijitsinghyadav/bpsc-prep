from dataclasses import dataclass, field

from models.parser_context import ParserContext


@dataclass
class QuestionBlock:
    """
    Represents a single question block extracted by the
    StructureParser before it is converted into a Question.
    """

    context: ParserContext
    lines: list[str] = field(default_factory=list)