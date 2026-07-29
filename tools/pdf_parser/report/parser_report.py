from models.validation_result import ValidationResult


class ParserReport:

    def print(self, results: list[ValidationResult]):

        total = len(results)

        valid = sum(r.is_valid for r in results)

        invalid = total - valid

        accuracy = (valid / total * 100) if total else 0

        print("\n")
        print("=" * 70)
        print("PARSER REPORT")
        print("=" * 70)

        print(f"Total Questions   : {total}")
        print(f"Valid Questions   : {valid}")
        print(f"Invalid Questions : {invalid}")
        print(f"Accuracy          : {accuracy:.2f}%")

        if invalid == 0:

            print("\n🎉 All questions parsed successfully!")

            return

        print("\nIssues Found:\n")

        for result in results:

            if result.is_valid:
                continue

            print(f"Question {result.question_number}")

            for error in result.errors:
                print(f"  - {error}")

            print()