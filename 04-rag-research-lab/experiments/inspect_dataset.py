import json
from pathlib import Path
from statistics import mean, median
from collections import Counter

from rag_lab.loader import load_jsonl


ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / "data" / "datasets" / "nsu_qa"

documents = load_jsonl(
    DATASET_DIR / "documents_nsu_qa.jsonl"
)

questions = load_jsonl(
    DATASET_DIR / "questions_nsu_qa.jsonl"
)


def print_statistics(name, values):

    if not values:
        print(f"\n--- {name}: no data ---")
        return

    print(f"\n--- {name} ---")
    print(f"Count:   {len(values)}")
    print(f"Min:     {min(values)}")
    print(f"Max:     {max(values)}")
    print(f"Mean:    {mean(values):.2f}")
    print(f"Median:  {median(values):.2f}")


print("=== DATASET OVERVIEW ===")
print(f"Documents: {len(documents)}")
print(f"Questions: {len(questions)}")

print("\n=== DATASET FIELDS ===")
print(f"Document fields: {list(documents[0])}")
print(f"Question fields: {list(questions[0])}")

# Detect the document text field

text_field = next(
    (
        field
        for field in ("page_content", "text", "content")
        if isinstance(documents[0].get(field), str)
    ),
    None
)

if text_field is None:
    raise ValueError("Document text field not found")

texts = [doc[text_field] for doc in documents]

print(f"\nText field: {text_field}")

# Document length

print_statistics(
    "DOCUMENT LENGTH (CHARACTERS)",
    [len(text) for text in texts]
)

print_statistics(
    "DOCUMENT LENGTH (WORDS)",
    [len(text.split()) for text in texts]
)

# Empty and duplicate documents

empty_count = sum(not text.strip() for text in texts)

text_counts = Counter(texts)

duplicate_count = sum(
    count - 1
    for count in text_counts.values()
    if count > 1
)

print("\n=== DATA QUALITY ===")
print(f"Empty documents: {empty_count}")
print(f"Duplicate document texts: {duplicate_count}")

# Records preview

print("\n=== FIRST DOCUMENT ===")
print(
    json.dumps(
        documents[0],
        ensure_ascii=False,
        indent=2
    )[:2000]
)

print("\n=== FIRST QUESTION ===")
print(
    json.dumps(
        questions[0],
        ensure_ascii=False,
        indent=2
    )
)
