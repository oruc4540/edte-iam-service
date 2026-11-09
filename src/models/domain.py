
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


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

    @field_validator("urn")
    @classmethod
    def validate_urn(cls, value: str) -> str:
        if not value.startswith("urn:actor:"):
            raise ValueError("Actor URN must start with 'urn:actor:'")
        return value


class Role(BaseModel):
    """A role that can inherit other roles and grant permissions."""

    model_config = ConfigDict(extra="forbid")

    urn: str
    name: str = Field(min_length=1)

    @field_validator("urn")
    @classmethod
    def validate_urn(cls, value: str) -> str:
        if not value.startswith("urn:role:"):
            raise ValueError("Role URN must start with 'urn:role:'")
        return value


class ResourceRef(BaseModel):
    """Reference to a resource managed by another EDTE service."""

    model_config = ConfigDict(extra="forbid")

    urn: str
    name: str = Field(min_length=1)

    @field_validator("urn")
    @classmethod
    def validate_urn(cls, value: str) -> str:
        if not value.startswith("urn:resource:"):
            raise ValueError("Resource URN must start with 'urn:resource:'")
        return value


class PermissionGrant(BaseModel):
    """Permission granted by a role on a resource."""

    model_config = ConfigDict(extra="forbid")

    role_urn: str
    resource_urn: str
    action: PermissionAction

    @field_validator("role_urn")
    @classmethod
    def validate_role_urn(cls, value: str) -> str:
        if not value.startswith("urn:role:"):
            raise ValueError("Role URN must start with 'urn:role:'")
        return value

    @field_validator("resource_urn")
    @classmethod
    def validate_resource_urn(cls, value: str) -> str:
        if not value.startswith("urn:resource:"):
            raise ValueError(
                "Resource URN must start with 'urn:resource:'"
            )
        return value
