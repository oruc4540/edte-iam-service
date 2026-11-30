
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.ingestion import runner


@pytest.fixture
def mock_driver():
    driver = MagicMock()
    driver.verify_connectivity.return_value = None
    return driver


@pytest.fixture
def mock_payload():
    return MagicMock()


def test_ingest_json_file_success(mock_driver, mock_payload):
    expected = {"actors": 1, "roles": 1}

    with (
        patch(
            "src.ingestion.runner.load_iam_json",
            return_value=mock_payload,
        ) as loader,
        patch(
            "src.ingestion.runner.create_driver",
            return_value=mock_driver,
        ),
        patch(
            "src.ingestion.runner.IAMRepository",
        ) as repository_class,
        patch(
            "src.ingestion.runner.IAMService",
        ) as service_class,
    ):
        service_class.return_value.ingest_configuration.return_value = expected

        result = runner.ingest_json_file(Path("config.json"))

    assert result == expected
    loader.assert_called_once_with(Path("config.json"))
    repository_class.assert_called_once()
    service_class.assert_called_once()
    mock_driver.verify_connectivity.assert_called_once()
    mock_driver.close.assert_called_once()


def test_ingest_csv_directory_success(mock_driver, mock_payload):
    expected = {"actors": 2, "roles": 3}

    with (
        patch(
            "src.ingestion.runner.load_iam_csv",
            return_value=mock_payload,
        ) as loader,
        patch(
            "src.ingestion.runner.create_driver",
            return_value=mock_driver,
        ),
        patch(
            "src.ingestion.runner.IAMRepository",
        ) as repository_class,
        patch(
            "src.ingestion.runner.IAMService",
        ) as service_class,
    ):
        service_class.return_value.ingest_configuration.return_value = expected

        result = runner.ingest_csv_directory(Path("csv_data"))

    assert result == expected
    loader.assert_called_once_with(Path("csv_data"))
    repository_class.assert_called_once()
    service_class.assert_called_once()
    mock_driver.verify_connectivity.assert_called_once()
    mock_driver.close.assert_called_once()


def test_driver_closes_when_ingestion_fails(mock_driver, mock_payload):
    with (
        patch(
            "src.ingestion.runner.load_iam_json",
            return_value=mock_payload,
        ),
        patch(
            "src.ingestion.runner.create_driver",
            return_value=mock_driver,
        ),
        patch(
            "src.ingestion.runner.IAMRepository",
        ),
        patch(
            "src.ingestion.runner.IAMService",
        ) as service_class,
    ):
        service_class.return_value.ingest_configuration.side_effect = (
            RuntimeError("Ingestion failed")
        )

        with pytest.raises(RuntimeError, match="Ingestion failed"):
            runner.ingest_json_file(Path("config.json"))

    mock_driver.close.assert_called_once()


def test_driver_closes_when_connectivity_check_fails(mock_driver, mock_payload):
    mock_driver.verify_connectivity.side_effect = RuntimeError(
        "Database unavailable"
    )

    with (
        patch(
            "src.ingestion.runner.load_iam_json",
            return_value=mock_payload,
        ),
        patch(
            "src.ingestion.runner.create_driver",
            return_value=mock_driver,
        ),
    ):
        with pytest.raises(RuntimeError, match="Database unavailable"):
            runner.ingest_json_file(Path("config.json"))

    mock_driver.close.assert_called_once()
