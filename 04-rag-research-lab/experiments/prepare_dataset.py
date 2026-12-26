import json
from pathlib import Path

from rag_lab.loader import load_jsonl
from rag_lab.preprocessing import (
    prepare_documents,
    prepare_questions
)


ROOT = Path(__file__).resolve().parents[1]

SOURCE_DIR = ROOT / "data" / "datasets" / "nsu_qa"
OUTPUT_DIR = ROOT / "data" / "processed" / "nsu_qa"


def save_jsonl(path: Path, records: list[dict]):

    with path.open("w", encoding="utf-8") as file:

        for record in records:
            line = json.dumps(record, ensure_ascii=False)
            file.write(line + "\n")


def main():

    raw_documents = load_jsonl(
        SOURCE_DIR / "documents_nsu_qa.jsonl"
    )

    raw_questions = load_jsonl(
        SOURCE_DIR / "questions_nsu_qa.jsonl"
    )

    documents = prepare_documents(raw_documents)

    questions = prepare_questions(
        raw_questions,
        documents
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    save_jsonl(
        OUTPUT_DIR / "documents.jsonl",
        documents
    )

    save_jsonl(
        OUTPUT_DIR / "questions.jsonl",
        questions
    )

    print("=== PREPROCESSING RESULTS ===")

    print(f"Input documents: {len(raw_documents)}")
    print(f"Output documents: {len(documents)}")

    print(
        f"Removed duplicates: "
        f"{len(raw_documents) - len(documents)}"
    )

    print(f"Input questions: {len(raw_questions)}")
    print(f"Output questions: {len(questions)}")

    print("\n=== VALIDATION ===")

    print(
        "Unique document IDs:",
        len({d["document_id"] for d in documents})
    )

    print(
        "Unique question IDs:",
        len({q["question_id"] for q in questions})
    )

    print(
        "Question-document links:",
        sum(
            len(q["relevant_document_ids"])
            for q in questions
        )
    )

    print("\n=== FIRST PROCESSED QUESTION ===")

    print(
        json.dumps(
            questions[0],
            ensure_ascii=False,
            indent=2
        )
    )

    print(f"\nSaved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()