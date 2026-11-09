
import pytest
from pydantic import ValidationError

from src.models.domain import (
    Actor,
    PermissionAction,
    PermissionGrant,
    ResourceRef,
    Role,
)


def test_valid_actor() -> None:
    actor = Actor(
        urn="urn:actor:usr_1024",
        name="Alice",
        department="Finance",
    )

    assert actor.name == "Alice"
    assert actor.urn == "urn:actor:usr_1024"


def test_invalid_actor_urn() -> None:
    with pytest.raises(ValidationError):
        Actor(
            urn="alice",
            name="Alice",
            department="Finance",
        )


def test_valid_role() -> None:
    role = Role(
        urn="urn:role:finance_operator",
        name="Finance Operator",
    )

    assert role.name == "Finance Operator"


def test_valid_resource() -> None:
    resource = ResourceRef(
        urn="urn:resource:billing_db:table:invoices",
        name="invoices",
    )

    assert resource.name == "invoices"


def test_valid_permission_grant() -> None:
    grant = PermissionGrant(
        role_urn="urn:role:finance_operator",
        resource_urn="urn:resource:billing_db:table:invoices",
        action=PermissionAction.READ,
    )

    assert grant.action == PermissionAction.READ


def test_invalid_permission_action() -> None:
    with pytest.raises(ValidationError):
        PermissionGrant(
            role_urn="urn:role:finance_operator",
            resource_urn="urn:resource:billing_db:table:invoices",
            action="DELETE",
        )

def test_invalid_empty_actor_identifier() -> None:
    with pytest.raises(ValidationError):
        Actor(
            urn="urn:actor:",
            name="Alice",
            department="Finance",
        )


def test_invalid_empty_role_identifier() -> None:
    with pytest.raises(ValidationError):
        Role(
            urn="urn:role:",
            name="Finance Operator",
        )


def test_invalid_resource_urn_missing_components() -> None:
    with pytest.raises(ValidationError):
        ResourceRef(
            urn="urn:resource:billing_db:table",
            name="invoices",
        )


def test_invalid_resource_urn_empty_component() -> None:
    with pytest.raises(ValidationError):
        ResourceRef(
            urn="urn:resource:billing_db::invoices",
            name="invoices",
        )


def test_invalid_permission_grant_role_urn() -> None:
    with pytest.raises(ValidationError):
        PermissionGrant(
            role_urn="urn:role:",
            resource_urn="urn:resource:billing_db:table:invoices",
            action=PermissionAction.READ,
        )
