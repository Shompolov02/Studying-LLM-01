import json
from pathlib import Path


def load_jsonl(path: str | Path) -> list[dict]:
    """Загружает записи из JSONL-файла."""

    path = Path(path)
    records = []

    with path.open("r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)

            except json.JSONDecodeError as error:
                raise ValueError(
                    f"{path}: invalid JSON at line {line_number}"
                ) from error

            if not isinstance(record, dict):
                raise ValueError(
                    f"{path}: expected an object at line {line_number}"
                )

            records.append(record)

    return records