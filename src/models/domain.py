
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


def validate_actor_urn(value: str) -> str:
    prefix = "urn:actor:"
    identifier = value.removeprefix(prefix)

    if not value.startswith(prefix) or not identifier.strip() or ":" in identifier:
        raise ValueError("Actor URN must follow urn:actor:{actor_id}")

    return value


def validate_role_urn(value: str) -> str:
    prefix = "urn:role:"
    identifier = value.removeprefix(prefix)

    if not value.startswith(prefix) or not identifier.strip() or ":" in identifier:
        raise ValueError("Role URN must follow urn:role:{role_id}")

    return value


def validate_resource_urn(value: str) -> str:
    prefix = "urn:resource:"

    if not value.startswith(prefix):
        raise ValueError("Resource URN must start with 'urn:resource:'")

    components = value.removeprefix(prefix).split(":")

    if len(components) != 3 or any(not part.strip() for part in components):
        raise ValueError(
            "Resource URN must follow "
            "urn:resource:{system_id}:{type}:{name}"
        )

    return value


class PermissionAction(str, Enum):
    """Actions that a role can grant on a resource."""

    READ = "READ"
    WRITE = "WRITE"
    EXECUTE = "EXECUTE"


class Actor(BaseModel):
    """A user or service identity in the IAM graph."""

    model_config = ConfigDict(extra="forbid")

    urn: str
    name: str = Field(min_length=1)
    department: str = Field(min_length=1)

    _validate_urn = field_validator("urn")(validate_actor_urn)


class Role(BaseModel):
    """A role that can inherit other roles and grant permissions."""

    model_config = ConfigDict(extra="forbid")

    urn: str
    name: str = Field(min_length=1)

    _validate_urn = field_validator("urn")(validate_role_urn)


class ResourceRef(BaseModel):
    """Reference to a resource managed by another EDTE service."""

    model_config = ConfigDict(extra="forbid")

    urn: str
    name: str = Field(min_length=1)

    _validate_urn = field_validator("urn")(validate_resource_urn)


class PermissionGrant(BaseModel):
    """Permission granted by a role on a resource."""

    model_config = ConfigDict(extra="forbid")

    role_urn: str
    resource_urn: str
    action: PermissionAction

    _validate_role_urn = field_validator("role_urn")(validate_role_urn)
    _validate_resource_urn = field_validator("resource_urn")(
        validate_resource_urn
    )
