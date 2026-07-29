from dataclasses import dataclass

@dataclass
class Exam:
    id: int = 0
    name: str = ""
    year: int | None = None