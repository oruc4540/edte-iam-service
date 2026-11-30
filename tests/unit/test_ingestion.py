
import json
from pathlib import Path

import pytest

from src.ingestion.csv_loader import load_iam_csv
from src.ingestion.json_loader import load_iam_json


VALID_CONFIG = {
    "actors": [
        {
            "urn": "urn:actor:test_user",
            "name": "Test User",
            "department": "IT",
        }
    ],
    "roles": [
        {
            "urn": "urn:role:test_role",
            "name": "Test Role",
        }
    ],
    "resources": [
        {
            "urn": "urn:resource:test_system:table:test_db",
            "name": "Test Database",
        }
    ],
    "assignments": [
        {
            "actor_urn": "urn:actor:test_user",
            "role_urn": "urn:role:test_role",
        }
    ],
    "inheritance": [],
    "grants": [
        {
            "role_urn": "urn:role:test_role",
            "resource_urn": "urn:resource:test_system:table:test_db",
            "action": "READ",
        }
    ],
}


def test_load_valid_json(tmp_path: Path) -> None:
    file_path = tmp_path / "iam.json"
    file_path.write_text(json.dumps(VALID_CONFIG), encoding="utf-8")

    result = load_iam_json(file_path)

    assert len(result.actors) == 1
    assert result.actors[0].name == "Test User"
    assert len(result.roles) == 1


def test_load_invalid_json(tmp_path: Path) -> None:
    file_path = tmp_path / "invalid.json"
    file_path.write_text("{invalid json}", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON"):
        load_iam_json(file_path)


def test_load_json_with_invalid_iam_data(tmp_path: Path) -> None:
    file_path = tmp_path / "invalid_iam.json"
    file_path.write_text(
        json.dumps({"actors": [{"name": "Missing URN"}]}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Invalid IAM configuration"):
        load_iam_json(file_path)


def test_load_valid_csv(tmp_path: Path) -> None:
    csv_data = {
        "actors.csv": (
            "urn,name,department\n"
            "urn:actor:test_user,Test User,IT\n"
        ),
        "roles.csv": (
            "urn,name\n"
            "urn:role:test_role,Test Role\n"
        ),
        "resources.csv": (
            "urn,name\n"
            "urn:resource:test_system:table:test_db,Test Database\n"
        ),
        "assignments.csv": (
            "actor_urn,role_urn\n"
            "urn:actor:test_user,urn:role:test_role\n"
        ),
        "inheritance.csv": "child_role_urn,parent_role_urn\n",
        "grants.csv": (
            "role_urn,resource_urn,action\n"
            "urn:role:test_role,urn:resource:test_system:table:test_db,READ\n"
        ),
    }

    for filename, content in csv_data.items():
        (tmp_path / filename).write_text(content, encoding="utf-8")

    result = load_iam_csv(tmp_path)

    assert len(result.actors) == 1
    assert result.actors[0].name == "Test User"
    assert len(result.grants) == 1


def test_load_csv_with_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="CSV file not found"):
        load_iam_csv(tmp_path)


def test_load_csv_without_header(tmp_path: Path) -> None:
    csv_data = {
        "actors.csv": "\n",
        "roles.csv": "urn,name\n",
        "resources.csv": "urn,name\n",
        "assignments.csv": "actor_urn,role_urn\n",
        "inheritance.csv": "child_role_urn,parent_role_urn\n",
        "grants.csv": "role_urn,resource_urn,action\n",
    }

    for filename, content in csv_data.items():
        (tmp_path / filename).write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="CSV file has no header"):
        load_iam_csv(tmp_path)


def test_load_csv_with_invalid_iam_data(tmp_path: Path) -> None:
    csv_data = {
        "actors.csv": "urn,name,department\ninvalid,Test User,IT\n",
        "roles.csv": "urn,name\nurn:role:test_role,Test Role\n",
        "resources.csv": "urn,name\n",
        "assignments.csv": "actor_urn,role_urn\n",
        "inheritance.csv": "child_role_urn,parent_role_urn\n",
        "grants.csv": "role_urn,resource_urn,action\n",
    }

    for filename, content in csv_data.items():
        (tmp_path / filename).write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid IAM CSV configuration"):
        load_iam_csv(tmp_path)

