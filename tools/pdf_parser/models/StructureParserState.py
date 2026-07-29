from enum import Enum, auto

class StructureParserState(Enum):
    WAIT_SUBJECT = auto()
    WAIT_HEADING = auto()
    WAIT_QUESTION = auto()
    IN_QUESTION = auto()