from dataclasses import dataclass

@dataclass
class ParserContext:
    subject: str = ""
    chapter: str = ""
    topic: str = ""