import time
from pathlib import Path

from config import PDF_FILE, OUTPUT_DIR
from core.document_builder import DocumentBuilder
from exporters.json_exporter import JsonExporter
from parsers.back_reference_resolver import resolve_back_references
from parsers.question_parser import QuestionParser
from parsers.structure_parser import StructureParser
from report.parser_report import ParserReport
from report.parser_statistics import ParserStatistics
from validators.question_validator import QuestionValidator


def main():
    start_time = time.perf_counter()

    # ------------------------------------------------------------------
    # Build Document
    # ------------------------------------------------------------------

    builder = DocumentBuilder(PDF_FILE)
    document = builder.build_document()

    with open("document.txt", "w", encoding="utf-8") as f:
        f.write(document)

    # ------------------------------------------------------------------
    # Structure Parsing
    # ------------------------------------------------------------------

    structure_parser = StructureParser()
    question_blocks = structure_parser.parse(document)

    print(f"\nQuestion Blocks Created : {len(question_blocks)}")

    # ------------------------------------------------------------------
    # Question Parsing
    # ------------------------------------------------------------------

    question_parser = QuestionParser()

    questions = [
        question_parser.parse(block)
        for block in question_blocks
    ]

    print(f"Questions Parsed : {len(questions)}")

    # ------------------------------------------------------------------
    # Back-Reference Resolution (Failure Mode F8)
    # ------------------------------------------------------------------

    resolve_back_references(questions)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    validator = QuestionValidator()

    results = [
        validator.validate(question)
        for question in questions
    ]

    # ------------------------------------------------------------------
    # Parser Report
    # ------------------------------------------------------------------

    ParserReport().print(results)

    # ------------------------------------------------------------------
    # Print Invalid Questions
    # ------------------------------------------------------------------

    for block, question, result in zip(question_blocks, questions, results):

        if result.is_valid:
            continue

        print(f"\nQuestion {question.question_number}")
        print("-" * 80)

        print("\n".join(block.lines))

        print("\nIssues:")
        for issue in result.errors:
            print(f" - {issue}")

        print("=" * 80)

    # ------------------------------------------------------------------
    # Export JSON
    # ------------------------------------------------------------------

    output_file = OUTPUT_DIR / "questions.json"

    JsonExporter().export(
        questions,
        output_file,
    )

    relative_path = output_file.relative_to(Path.cwd())
    print(f"\nQuestions exported to {relative_path}")

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    ParserStatistics().print(questions)

    # ------------------------------------------------------------------
    # Execution Time
    # ------------------------------------------------------------------

    elapsed = time.perf_counter() - start_time
    print(f"\nCompleted in {elapsed:.2f} seconds")


if __name__ == "__main__":
    main()