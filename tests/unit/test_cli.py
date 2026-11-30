
import sys
from unittest.mock import MagicMock

import pytest

from src import cli


def test_json_ingestion_success(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        ["cli", "ingest-iam", "--format", "json", "--path", "config.json"],
    )

    monkeypatch.setattr(
        cli,
        "ingest_json_file",
        lambda path: {"actors": 2, "roles": 3},
    )

    cli.main()

    output = capsys.readouterr().out

    assert "IAM INGESTION SUCCESSFUL" in output
    assert "Actors: 2" in output
    assert "Roles: 3" in output


def test_csv_ingestion_success(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        ["cli", "ingest-iam", "--format", "csv", "--path", "data/csv"],
    )

    monkeypatch.setattr(
        cli,
        "ingest_csv_directory",
        lambda path: {"actors": 2, "roles": 3},
    )

    cli.main()

    output = capsys.readouterr().out

    assert "IAM INGESTION SUCCESSFUL" in output
    assert "Actors: 2" in output
    assert "Roles: 3" in output


def test_json_ingestion_failure(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        ["cli", "ingest-iam", "--format", "json", "--path", "bad.json"],
    )

    def fail_ingestion(path):
        raise ValueError("Invalid configuration")

    monkeypatch.setattr(cli, "ingest_json_file", fail_ingestion)

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 1
    assert "COMMAND FAILED: Invalid configuration" in capsys.readouterr().err


def test_audit_actor_with_permissions(monkeypatch, capsys):
    driver = MagicMock()
    repository = MagicMock()
    service = MagicMock()

    monkeypatch.setattr(cli, "create_driver", lambda: driver)
    monkeypatch.setattr(cli, "IAMRepository", lambda *args: repository)
    monkeypatch.setattr(cli, "IAMService", lambda repo: service)

    service.get_effective_permissions.return_value = [
        {"resource": "Customer Database", "action": "READ"}
    ]

    monkeypatch.setattr(
        sys,
        "argv",
        ["cli", "audit-actor", "--urn", "urn:actor:test_user"],
    )

    cli.main()

    output = capsys.readouterr().out

    assert "Effective permissions for urn:actor:test_user:" in output
    assert "Customer Database" in output
    driver.verify_connectivity.assert_called_once()
    driver.close.assert_called_once()


def test_audit_actor_without_permissions(monkeypatch, capsys):
    driver = MagicMock()
    service = MagicMock()

    monkeypatch.setattr(cli, "create_driver", lambda: driver)
    monkeypatch.setattr(cli, "IAMRepository", lambda *args: MagicMock())
    monkeypatch.setattr(cli, "IAMService", lambda repo: service)

    service.get_effective_permissions.return_value = []

    monkeypatch.setattr(
        sys,
        "argv",
        ["cli", "audit-actor", "--urn", "urn:actor:unknown"],
    )

    cli.main()

    output = capsys.readouterr().out

    assert "No effective permissions found." in output
    driver.close.assert_called_once()


def test_audit_actor_connection_failure(monkeypatch, capsys):
    driver = MagicMock()
    driver.verify_connectivity.side_effect = RuntimeError("Database unavailable")

    monkeypatch.setattr(cli, "create_driver", lambda: driver)

    monkeypatch.setattr(
        sys,
        "argv",
        ["cli", "audit-actor", "--urn", "urn:actor:test_user"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 1
    assert "Database unavailable" in capsys.readouterr().err
    driver.close.assert_called_once()


def test_cli_requires_command(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["cli"])

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2
