import csv
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from src.schemas.iam_schemas import IAMIngestRequest


def _read_csv(file_path: Path) -> list[dict[str, Any]]:
    try:
        with file_path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)

            if reader.fieldnames is None:
                raise ValueError(f"CSV file has no header: {file_path}")

            return [
                {
                    key: value.strip() if value is not None else ""
                    for key, value in row.items()
                }
                for row in reader
            ]

    except FileNotFoundError as exc:
        raise ValueError(f"CSV file not found: {file_path}") from exc


def load_iam_csv(directory: Path) -> IAMIngestRequest:
    data: dict[str, Any] = {
        "actors": _read_csv(directory / "actors.csv"),
        "roles": _read_csv(directory / "roles.csv"),
        "resources": _read_csv(directory / "resources.csv"),
        "assignments": _read_csv(directory / "assignments.csv"),
        "inheritance": _read_csv(directory / "inheritance.csv"),
        "grants": _read_csv(directory / "grants.csv"),
    }

    try:
        return IAMIngestRequest.model_validate(data)
    except ValidationError as exc:
        raise ValueError(
            f"Invalid IAM CSV configuration in {directory}: {exc}"
        ) from exc