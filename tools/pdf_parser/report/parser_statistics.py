from models.answer_status import AnswerStatus
from models.question import Question


class ParserStatistics:
    """
    Prints useful statistics about parsed questions.
    """

    def print(self, questions: list[Question]) -> None:

        total = len(questions)

        four_options = sum(len(q.options) == 4 for q in questions)
        five_options = sum(len(q.options) == 5 for q in questions)

        images = sum(q.image_path is not None for q in questions)

        disputed = sum(
            q.answer_status == AnswerStatus.DISPUTED
            for q in questions
        )

        subjects = len({q.subject for q in questions})
        chapters = len({q.chapter for q in questions})
        topics = len({q.topic for q in questions})

        print("\n")
        print("=" * 70)
        print("PARSER STATISTICS")
        print("=" * 70)

        print(f"Subjects               : {subjects}")
        print(f"Chapters               : {chapters}")
        print(f"Topics                 : {topics}")
        print(f"Questions              : {total}")
        print(f"4 Option Questions     : {four_options}")
        print(f"5 Option Questions     : {five_options}")
        print(f"Questions With Images  : {images}")
        print(f"Disputed Answers       : {disputed}")

        print("=" * 70)