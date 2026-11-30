
from unittest.mock import MagicMock

import pytest

from src.models.domain import Actor, PermissionGrant, ResourceRef, Role
from src.schemas.iam_schemas import (
    IAMAssignment,
    IAMIngestRequest,
    RoleInheritance,
)
from src.services.iam_service import IAMService


@pytest.fixture
def repository():
    return MagicMock()


@pytest.fixture
def service(repository):
    return IAMService(repository)


def test_register_actor(service, repository):
    actor = Actor(
        urn="urn:actor:test_user",
        name="Test User",
        department="IT",
    )

    service.register_actor(actor)

    repository.upsert_actor.assert_called_once_with(actor)


def test_register_role(service, repository):
    role = Role(
        urn="urn:role:test_role",
        name="Test Role",
    )

    service.register_role(role)

    repository.upsert_role.assert_called_once_with(role)


def test_register_resource(service, repository):
    resource = ResourceRef(
        urn="urn:resource:test_system:table:test_db",
        name="Test Database",
    )

    service.register_resource(resource)

    repository.upsert_resource.assert_called_once_with(resource)


def test_assign_role(service, repository):
    service.assign_role(
        "urn:actor:test_user",
        "urn:role:test_role",
    )

    repository.assign_role.assert_called_once_with(
        "urn:actor:test_user",
        "urn:role:test_role",
    )


def test_revoke_role(service, repository):
    service.revoke_role(
        "urn:actor:test_user",
        "urn:role:test_role",
    )

    repository.revoke_role.assert_called_once_with(
        "urn:actor:test_user",
        "urn:role:test_role",
    )


def test_add_role_inheritance(service, repository):
    service.add_role_inheritance(
        "urn:role:junior",
        "urn:role:senior",
    )

    repository.add_role_inheritance.assert_called_once_with(
        "urn:role:junior",
        "urn:role:senior",
    )


def test_grant_permission(service, repository):
    grant = PermissionGrant(
        role_urn="urn:role:test_role",
        resource_urn="urn:resource:test_system:table:test_db",
        action="READ",
    )

    service.grant_permission(grant)

    repository.grant_permission.assert_called_once_with(grant)


def test_ingest_empty_configuration(service):
    payload = IAMIngestRequest()

    result = service.ingest_configuration(payload)

    assert result == {
        "actors": 0,
        "roles": 0,
        "resources": 0,
        "assignments": 0,
        "inheritance": 0,
        "grants": 0,
    }


def test_ingest_complete_configuration(service, repository):
    payload = IAMIngestRequest(
        actors=[
            Actor(
                urn="urn:actor:test_user",
                name="Test User",
                department="IT",
            )
        ],
        roles=[
            Role(
                urn="urn:role:test_role",
                name="Test Role",
            )
        ],
        resources=[
            ResourceRef(
                urn="urn:resource:test_system:table:test_db",
                name="Test Database",
            )
        ],
        assignments=[
            IAMAssignment(
                actor_urn="urn:actor:test_user",
                role_urn="urn:role:test_role",
            )
        ],
        inheritance=[
            RoleInheritance(
                child_role_urn="urn:role:junior",
                parent_role_urn="urn:role:senior",
            )
        ],
        grants=[
            PermissionGrant(
                role_urn="urn:role:test_role",
                resource_urn="urn:resource:test_system:table:test_db",
                action="READ",
            )
        ],
    )

    result = service.ingest_configuration(payload)

    assert result == {
        "actors": 1,
        "roles": 1,
        "resources": 1,
        "assignments": 1,
        "inheritance": 1,
        "grants": 1,
    }

    repository.upsert_actor.assert_called_once()
    repository.upsert_role.assert_called_once()
    repository.upsert_resource.assert_called_once()
    repository.assign_role.assert_called_once()
    repository.add_role_inheritance.assert_called_once()
    repository.grant_permission.assert_called_once()


def test_ingest_multiple_actors_and_roles(service, repository):
    payload = IAMIngestRequest(
        actors=[
            Actor(
                urn="urn:actor:user_one",
                name="User One",
                department="IT",
            ),
            Actor(
                urn="urn:actor:user_two",
                name="User Two",
                department="HR",
            ),
        ],
        roles=[
            Role(
                urn="urn:role:role_one",
                name="Role One",
            ),
            Role(
                urn="urn:role:role_two",
                name="Role Two",
            ),
        ],
    )

    result = service.ingest_configuration(payload)

    assert result["actors"] == 2
    assert result["roles"] == 2
    assert repository.upsert_actor.call_count == 2
    assert repository.upsert_role.call_count == 2
