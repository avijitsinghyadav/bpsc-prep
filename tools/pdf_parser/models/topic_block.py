from dataclasses import dataclass, field

from models.parser_context import ParserContext
from models.question_block import QuestionBlock


@dataclass
class TopicBlock:

    context: ParserContext

    title: str = ""

    questions: list[QuestionBlock] = field(default_factory=list)