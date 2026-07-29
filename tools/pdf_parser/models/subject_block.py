from dataclasses import dataclass, field

from models.chapter_block import ChapterBlock


@dataclass
class SubjectBlock:

    title: str = ""

    chapters: list[ChapterBlock] = field(default_factory=list)