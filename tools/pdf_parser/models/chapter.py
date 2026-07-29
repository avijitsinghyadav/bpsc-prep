from dataclasses import dataclass, field

from models.parser_context import ParserContext
from models.topic_block import TopicBlock


@dataclass
class ChapterBlock:

    context: ParserContext

    title: str = ""

    topics: list[TopicBlock] = field(default_factory=list)