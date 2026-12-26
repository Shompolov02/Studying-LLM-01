from pathlib import Path
from collections import Counter, defaultdict

from rag_lab.loader import load_jsonl


ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / "data" / "datasets" / "nsu_qa"

documents = load_jsonl(
    DATASET_DIR / "documents_nsu_qa.jsonl"
)

questions = load_jsonl(
    DATASET_DIR / "questions_nsu_qa.jsonl"
)


# 1. Check identifiers

document_ids = [doc["id"] for doc in documents]
question_ids = [q["id"] for q in questions]

document_id_set = set(document_ids)
question_id_set = set(question_ids)

duplicate_document_ids = [
    doc_id
    for doc_id, count in Counter(document_ids).items()
    if count > 1
]

duplicate_question_ids = [
    q_id
    for q_id, count in Counter(question_ids).items()
    if count > 1
]

print("=== IDENTIFIER INTEGRITY ===")
print(f"Unique document IDs: {len(document_id_set)}")
print(f"Unique question IDs: {len(question_id_set)}")
print(f"Duplicate document IDs: {duplicate_document_ids}")
print(f"Duplicate question IDs: {duplicate_question_ids}")


# 2. Check references

question_links = {
    (q["id"], doc_id)
    for q in questions
    for doc_id in q["related_pages"]
}

document_links = {
    (q_id, doc["id"])
    for doc in documents
    for q_id in doc["qa_reference"]
}

missing_documents = {
    doc_id
    for q_id, doc_id in question_links
    if doc_id not in document_id_set
}

missing_questions = {
    q_id
    for q_id, doc_id in document_links
    if q_id not in question_id_set
}

print("\n=== REFERENCE INTEGRITY ===")
print(f"Question -> document links: {len(question_links)}")
print(f"Document -> question links: {len(document_links)}")
print(f"Missing document IDs: {sorted(missing_documents)}")
print(f"Missing question IDs: {sorted(missing_questions)}")

only_question = question_links - document_links
only_document = document_links - question_links

print(f"Links only in questions: {len(only_question)}")
print(f"Links only in documents: {len(only_document)}")

print(f"Examples: {sorted(only_question)[:5]}")
print(f"Examples: {sorted(only_document)[:5]}")


# 3. Relevant documents per question

distribution = Counter(
    len(set(q["related_pages"]))
    for q in questions
)

print("\n=== RELEVANT DOCUMENTS PER QUESTION ===")

for count, frequency in sorted(distribution.items()):
    print(f"{count} documents: {frequency} questions")


# 4. Group identical document texts

text_groups = defaultdict(list)

for doc in documents:
    text_groups[doc["text"]].append(doc["id"])

duplicate_groups = [
    ids
    for ids in text_groups.values()
    if len(ids) > 1
]

duplicate_groups.sort(key=len, reverse=True)

print("\n=== DUPLICATE TEXT GROUPS ===")
print(f"Unique texts: {len(text_groups)}")
print(f"Duplicate groups: {len(duplicate_groups)}")

print("\nTop 10 duplicate groups:")

for ids in duplicate_groups[:10]:
    print(f"Copies: {len(ids)}, IDs: {ids}")


# 5. Check references to identical texts

documents_by_id = {
    doc["id"]: doc
    for doc in documents
}

affected_questions = []

for q in questions:
    relevant_ids = set(q["related_pages"])

    relevant_texts = {
        documents_by_id[doc_id]["text"]
        for doc_id in relevant_ids
        if doc_id in documents_by_id
    }

    alias_ids = {
        doc_id
        for text in relevant_texts
        for doc_id in text_groups[text]
    }

    extra_ids = alias_ids - relevant_ids

    if extra_ids:
        affected_questions.append(
            (q["id"], sorted(extra_ids))
        )

print("\n=== DUPLICATE IMPACT ON EVALUATION ===")
print(f"Affected questions: {len(affected_questions)}")
print(f"Examples: {affected_questions[:5]}")


# 6. Check empty questions and answers

empty_questions = [
    q["id"]
    for q in questions
    if not q["question"].strip()
]

empty_answers = [
    q["id"]
    for q in questions
    if not q["answer"].strip()
]

print("\n=== QUESTION QUALITY ===")
print(f"Empty questions: {empty_questions}")
print(f"Empty answers: {empty_answers}")

# 7. Check duplicate ID content

doc_id_groups = defaultdict(list)
question_id_groups = defaultdict(list)

for doc in documents:
    doc_id_groups[doc["id"]].append(doc)

for q in questions:
    question_id_groups[q["id"]].append(q)


duplicate_docs = [
    group for group in doc_id_groups.values()
    if len(group) > 1
]

duplicate_questions = [
    group for group in question_id_groups.values()
    if len(group) > 1
]

print("\n=== DUPLICATE ID CONTENT ===")

print("Document groups with different texts:",
      sum(
          len({doc["text"] for doc in group}) > 1
          for group in duplicate_docs
      ))

print("Document groups with different references:",
      sum(
          len({
              frozenset(doc["qa_reference"])
              for doc in group
          }) > 1
          for group in duplicate_docs
      ))

print("Question groups with different questions:",
      sum(
          len({q["question"] for q in group}) > 1
          for group in duplicate_questions
      ))

print("Question groups with different answers:",
      sum(
          len({q["answer"] for q in group}) > 1
          for group in duplicate_questions
      ))

print("Question groups with different related pages:",
      sum(
          len({
              frozenset(q["related_pages"])
              for q in group
          }) > 1
          for group in duplicate_questions
      ))


print("\n=== DUPLICATE QUESTION EXAMPLES ===")

for group in duplicate_questions[:3]:

    print(f"\nQuestion ID: {group[0]['id']}")

    for q in group:
        print(f"Question: {q['question']}")
        print(f"Related pages: {q['related_pages']}")