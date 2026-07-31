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
        verified_data = []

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

            # Verified MCQ
            if (
                len(question.options) in (4, 5)
                and question.question.strip()
                and question.answer.strip().lower() in ("a", "b", "c", "d", "e")
            ):
                verified_data.append(item)

        output_path = Path(output_file)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        # Export all questions
        with open(output_path, "w", encoding="utf-8") as file:

            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False,
            )

        # Export verified questions
        verified_path = output_path.with_name("questions_verified.json")

        with open(verified_path, "w", encoding="utf-8") as file:

            json.dump(
                verified_data,
                file,
                indent=4,
                ensure_ascii=False,
            )

        print("\n" + "=" * 60)
        print("EXPORT SUMMARY")
        print("=" * 60)
        print(f"Total Questions      : {len(data)}")
        print(f"Verified Questions   : {len(verified_data)}")
        print(f"Rejected Questions   : {len(data) - len(verified_data)}")
        print("=" * 60)