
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
