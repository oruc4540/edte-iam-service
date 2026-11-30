
from unittest.mock import MagicMock, patch

import pytest

from src.graph import driver as graph_driver


def test_create_driver_uses_configured_credentials():
    with patch.object(
        graph_driver.GraphDatabase,
        "driver",
        return_value="mock-driver",
    ) as create:
        result = graph_driver.create_driver()

    assert result == "mock-driver"
    create.assert_called_once_with(
        graph_driver.NEO4J_URI,
        auth=(
            graph_driver.NEO4J_USERNAME,
            graph_driver.NEO4J_PASSWORD,
        ),
    )


def test_verify_connection_success():
    mock_driver = MagicMock()
    mock_session = MagicMock()
    mock_record = {"connection_test": 1}

    mock_driver.__enter__.return_value = mock_driver
    mock_driver.session.return_value.__enter__.return_value = mock_session
    mock_session.run.return_value.single.return_value = mock_record

    with patch.object(
        graph_driver,
        "create_driver",
        return_value=mock_driver,
    ):
        graph_driver.verify_connection()

    mock_driver.verify_connectivity.assert_called_once()
    mock_driver.session.assert_called_once_with(
        database=graph_driver.NEO4J_DATABASE
    )
    mock_session.run.assert_called_once_with(
        "RETURN 1 AS connection_test"
    )
    mock_driver.__exit__.assert_called_once()


def test_verify_connection_fails_when_record_is_missing():
    mock_driver = MagicMock()
    mock_session = MagicMock()

    mock_driver.__enter__.return_value = mock_driver
    mock_driver.session.return_value.__enter__.return_value = mock_session
    mock_session.run.return_value.single.return_value = None

    with patch.object(
        graph_driver,
        "create_driver",
        return_value=mock_driver,
    ):
        with pytest.raises(
            RuntimeError,
            match="Neo4j connection test failed",
        ):
            graph_driver.verify_connection()

    mock_driver.__exit__.assert_called_once()


def test_verify_connection_fails_when_result_is_incorrect():
    mock_driver = MagicMock()
    mock_session = MagicMock()

    mock_driver.__enter__.return_value = mock_driver
    mock_driver.session.return_value.__enter__.return_value = mock_session
    mock_session.run.return_value.single.return_value = {
        "connection_test": 0
    }

    with patch.object(
        graph_driver,
        "create_driver",
        return_value=mock_driver,
    ):
        with pytest.raises(
            RuntimeError,
            match="Neo4j connection test failed",
        ):
            graph_driver.verify_connection()

    mock_driver.__exit__.assert_called_once()


def test_verify_connection_propagates_connectivity_error():
    mock_driver = MagicMock()
    mock_driver.__enter__.return_value = mock_driver
    mock_driver.verify_connectivity.side_effect = RuntimeError(
        "Database unavailable"
    )

    with patch.object(
        graph_driver,
        "create_driver",
        return_value=mock_driver,
    ):
        with pytest.raises(RuntimeError, match="Database unavailable"):
            graph_driver.verify_connection()

    mock_driver.__exit__.assert_called_once()
