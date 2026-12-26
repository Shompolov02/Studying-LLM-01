def normalize_text(text: str) -> str:
    """Минимальная нормализация текста."""

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")
    text = text.strip()

    return text


def prepare_documents(documents: list[dict]) -> list[dict]:
    """Нормализация и дедупликация документов."""

    unique_documents = {}

    for doc in documents:

        document_id = doc["id"]
        text = normalize_text(doc["text"])

        if not text:
            raise ValueError(
                f"Empty document: {document_id}"
            )

        if document_id in unique_documents:

            existing_text = unique_documents[document_id]["text"]

            if existing_text != text:
                raise ValueError(
                    f"Conflicting texts for document ID: {document_id}"
                )

            continue

        unique_documents[document_id] = {
            "document_id": document_id,
            "text": text
        }

    return list(unique_documents.values())


def prepare_questions(
    questions: list[dict],
    documents: list[dict]
) -> list[dict]:
    """Подготовка тестовых вопросов."""

    document_ids = {
        doc["document_id"]
        for doc in documents
    }

    prepared_questions = []

    for index, q in enumerate(questions, start=1):

        question_id = f"q_{index:04d}"

        relevant_ids = list(
            dict.fromkeys(q["related_pages"])
        )

        missing_ids = set(relevant_ids) - document_ids

        if missing_ids:
            raise ValueError(
                f"{question_id}: missing documents {missing_ids}"
            )

        question = normalize_text(q["question"])
        answer = normalize_text(q["answer"])

        if not question or not answer:
            raise ValueError(
                f"{question_id}: empty question or answer"
            )

        prepared_questions.append({
            "question_id": question_id,
            "source_question_id": q["id"],
            "source_record": index,
            "question": question,
            "reference_answer": answer,
            "relevant_document_ids": relevant_ids
        })

    return prepared_questions