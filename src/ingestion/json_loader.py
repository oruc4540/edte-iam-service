
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from src.schemas.iam_schemas import IAMIngestRequest


def load_iam_json(file_path: Path) -> IAMIngestRequest:
    """Load and validate IAM configuration from a JSON file."""
    try:
        with file_path.open("r", encoding="utf-8") as file:
            data: Any = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in {file_path}: {exc}"
        ) from exc

    try:
        return IAMIngestRequest.model_validate(data)
    except ValidationError as exc:
        raise ValueError(
            f"Invalid IAM configuration in {file_path}: {exc}"
        ) from exc
