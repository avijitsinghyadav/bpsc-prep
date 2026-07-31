import json
from collections import Counter


def load_questions():
    with open("output/questions.json", "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    questions = load_questions()

    duplicate_numbers = []
    empty_questions = []
    invalid_options = []
    invalid_answers = []
    missing_explanations = []

    counter = Counter()

    for q in questions:

        number = q["question_number"]
        counter[number] += 1

        if not q["question"].strip():
            empty_questions.append(number)

        option_count = len(q["options"])
        if option_count not in (4, 5):
            invalid_options.append((number, option_count))

        answer = q["answer"].lower()
        if answer not in ("a", "b", "c", "d", "e"):
            invalid_answers.append((number, answer))

        if not q["explanation"].strip():
            missing_explanations.append(number)

    duplicate_numbers = [
        num for num, count in counter.items() if count > 1
    ]

    print("=" * 70)
    print("VALIDATION REPORT")
    print("=" * 70)

    print(f"Questions               : {len(questions)}")
    print(f"Duplicate Numbers       : {len(duplicate_numbers)}")
    print(f"Empty Questions         : {len(empty_questions)}")
    print(f"Invalid Option Count    : {len(invalid_options)}")
    print(f"Invalid Answers         : {len(invalid_answers)}")
    print(f"Missing Explanations    : {len(missing_explanations)}")

    if duplicate_numbers:
        print("\nDuplicate Question Numbers:")
        print(duplicate_numbers[:20])

    if invalid_options:
        print("\nInvalid Option Count:")
        for q in questions:
            if len(q["options"]) == 0:
                print("=" * 80)
                print(json.dumps(q, indent=4))
                break

    if invalid_answers:
        print("\nInvalid Answers:")
        print(invalid_answers[:20])

    if empty_questions:
        print("\nEmpty Questions:")
        print(empty_questions[:20])

    if missing_explanations:
        print("\nMissing Explanations:")
        print(missing_explanations[:20])


if __name__ == "__main__":
    main()