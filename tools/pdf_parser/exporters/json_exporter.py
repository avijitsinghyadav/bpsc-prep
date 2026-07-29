import json
from dataclasses import asdict
from pathlib import Path

from models.question import Question


class JsonExporter:
    """
    Exports parsed questions to a JSON file.
    """

    def export(
        self,
        questions: list[Question],
        output_file: str,
    ) -> None:

        data = []

        for question in questions:

            item = asdict(question)

            # Enum -> string
            item["answer_status"] = question.answer_status.value

            # Convert exam string into list
            if question.exam:
                item["exam"] = [
                    exam.strip()
                    for exam in question.exam.split("|")
                ]
            else:
                item["exam"] = []

            data.append(item)

        Path(output_file).parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with open(output_file, "w", encoding="utf-8") as file:

            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False,
            )