
from pydantic import BaseModel, ConfigDict, Field

from src.models.domain import (
    Actor,
    PermissionGrant,
    ResourceRef,
    Role,
)


class IAMAssignment(BaseModel):
    """Assign a role to an actor."""

    model_config = ConfigDict(extra="forbid")

    actor_urn: str
    role_urn: str


class RoleInheritance(BaseModel):
    """Define inheritance from a parent role."""

    model_config = ConfigDict(extra="forbid")

    child_role_urn: str
    parent_role_urn: str


class IAMIngestRequest(BaseModel):
    """IAM entities and relationships to ingest."""

    model_config = ConfigDict(extra="forbid")

    actors: list[Actor] = Field(default_factory=list)
    roles: list[Role] = Field(default_factory=list)
    resources: list[ResourceRef] = Field(default_factory=list)
    assignments: list[IAMAssignment] = Field(default_factory=list)
    inheritance: list[RoleInheritance] = Field(default_factory=list)
    grants: list[PermissionGrant] = Field(default_factory=list)
