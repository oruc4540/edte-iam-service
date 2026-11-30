
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from src.main import app, get_driver, get_iam_service


@pytest.fixture
def service():
    return MagicMock()


@pytest.fixture
def client(service):
    mock_driver = MagicMock()

    app.dependency_overrides[get_iam_service] = lambda: service
    app.dependency_overrides[get_driver] = lambda: mock_driver

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_revoke_role(client, service):
    response = client.delete(
        "/api/v1/iam/actors/urn:actor:alex/roles/urn:role:admin"
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Role assignment revoked successfully",
        "actor_urn": "urn:actor:alex",
        "role_urn": "urn:role:admin",
    }
    service.revoke_role.assert_called_once_with(
        "urn:actor:alex",
        "urn:role:admin",
    )


def test_ingest_iam(client, service):
    service.ingest_configuration.return_value = {
        "actors": 1,
        "roles": 1,
        "resources": 1,
        "assignments": 1,
        "inheritance": 0,
        "grants": 1,
    }

    payload = {
        "actors": [
            {
                "urn": "urn:actor:alex",
                "name": "Alex",
                "department": "IT",
            }
        ],
        "roles": [{"urn": "urn:role:admin", "name": "Admin"}],
        "resources": [
            {
                "urn": "urn:resource:test_system:table:users",
                "name": "Users",
            }
        ],
        "assignments": [
            {
                "actor_urn": "urn:actor:alex",
                "role_urn": "urn:role:admin",
            }
        ],
        "inheritance": [],
        "grants": [
            {
                "role_urn": "urn:role:admin",
                "resource_urn": "urn:resource:test_system:table:users",
                "action": "READ",
            }
        ],
    }

    response = client.post("/api/v1/iam/ingest", json=payload)

    assert response.status_code == 200
    assert response.json()["actors"] == 1
    assert response.json()["roles"] == 1
    service.ingest_configuration.assert_called_once()


def test_effective_permissions(client, service):
    service.get_effective_permissions.return_value = [
        {
            "role_urn": "urn:role:admin",
            "resource_urn": "urn:resource:test_system:table:users",
            "resource_name": "Users",
            "action": "READ",
        }
    ]

    response = client.get(
        "/api/v1/iam/actors/urn:actor:alex/effective-permissions"
    )

    assert response.status_code == 200
    assert response.json()["actor_urn"] == "urn:actor:alex"
    assert len(response.json()["permissions"]) == 1
    service.get_effective_permissions.assert_called_once_with(
        "urn:actor:alex"
    )


def test_access_paths(client, service):
    service.get_role_inheritance_paths.return_value = [
        ["urn:role:admin", "urn:role:employee"]
    ]

    response = client.get(
        "/api/v1/iam/paths",
        params={
            "actor_urn": "urn:actor:alex",
            "resource_urn": "urn:resource:test_system:table:users",
        },
    )

    assert response.status_code == 200
    assert response.json()["paths"] == [
        ["urn:role:admin", "urn:role:employee"]
    ]
    service.get_role_inheritance_paths.assert_called_once_with(
        "urn:actor:alex",
        "urn:resource:test_system:table:users",
    )


def test_toxic_combinations(client):
    mock_driver = MagicMock()
    session = mock_driver.session.return_value.__enter__.return_value
    session.run.return_value = [
        {
            "actor_urn": "urn:actor:alex",
            "resource_a": "urn:resource:test_system:table:customers",
            "action_a": "READ",
            "resource_b": "urn:resource:test_system:table:payments",
            "action_b": "WRITE",
        }
    ]

    app.dependency_overrides[get_driver] = lambda: mock_driver

    response = client.get(
        "/api/v1/iam/conflicts/toxic-combinations",
        params={"rule_a": "READ", "rule_b": "WRITE"},
    )

    assert response.status_code == 200
    assert response.json()["rule_a"] == "READ"
    assert response.json()["rule_b"] == "WRITE"
    assert len(response.json()["matches"]) == 1
    assert response.json()["matches"][0]["actor_urn"] == "urn:actor:alex"


def test_ingest_rejects_invalid_payload(client):
    response = client.post(
        "/api/v1/iam/ingest",
        json={"actors": "not-a-list"},
    )

    assert response.status_code == 422
