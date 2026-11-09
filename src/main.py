
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from neo4j import Driver

from src.config import NEO4J_DATABASE
from src.graph.driver import create_driver
from src.graph.iam_repository import IAMRepository
from src.models.domain import (
    Actor,
    PermissionGrant,
    ResourceRef,
    Role,
)
from src.services.iam_service import IAMService


app = FastAPI(
    title="EDTE Identity and Entitlement Resolver",
    version="0.1.0",
    description="Team 2 Security and IAM REST API.",
)


class IAMIngestRequest(BaseModel):
    """IAM entities and relationships to ingest."""

    model_config = ConfigDict(extra="forbid")

    actors: list[Actor] = Field(default_factory=list)
    roles: list[Role] = Field(default_factory=list)
    resources: list[ResourceRef] = Field(default_factory=list)
    assignments: list[dict[str, str]] = Field(default_factory=list)
    inheritance: list[dict[str, str]] = Field(default_factory=list)
    grants: list[PermissionGrant] = Field(default_factory=list)


class ToxicCombinationResponse(BaseModel):
    """Permissions found for a requested combination of actions."""

    rule_a: str
    rule_b: str
    matches: list[dict[str, str]]


def get_driver() -> Driver:
    """Create a Neo4j driver for an API request."""
    return create_driver()


def get_iam_service(
    driver: Annotated[Driver, Depends(get_driver)],
) -> IAMService:
    """Build the IAM service using the configured Neo4j database."""
    return IAMService(IAMRepository(driver, NEO4J_DATABASE))


@app.get("/health")
def health_check() -> dict[str, str]:
    """Check API availability."""
    return {"status": "ok"}


@app.post("/api/v1/iam/ingest")
def ingest_iam(
    payload: IAMIngestRequest,
    service: Annotated[IAMService, Depends(get_iam_service)],
    driver: Annotated[Driver, Depends(get_driver)],
) -> dict[str, int]:
    """Ingest actors, roles, resources, assignments, inheritance and grants."""
    try:
        for actor in payload.actors:
            service.register_actor(actor)

        for role in payload.roles:
            service.register_role(role)

        for resource in payload.resources:
            service.register_resource(resource)

        for assignment in payload.assignments:
            actor_urn = assignment.get("actor_urn")
            role_urn = assignment.get("role_urn")

            if not actor_urn or not role_urn:
                raise HTTPException(
                    status_code=422,
                    detail="Each assignment requires actor_urn and role_urn.",
                )

            service.assign_role(actor_urn, role_urn)

        for relationship in payload.inheritance:
            child_urn = relationship.get("child_role_urn")
            parent_urn = relationship.get("parent_role_urn")

            if not child_urn or not parent_urn:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Each inheritance entry requires "
                        "child_role_urn and parent_role_urn."
                    ),
                )

            service.add_role_inheritance(child_urn, parent_urn)

        for grant in payload.grants:
            service.grant_permission(grant)

        return {
            "actors": len(payload.actors),
            "roles": len(payload.roles),
            "resources": len(payload.resources),
            "assignments": len(payload.assignments),
            "inheritance": len(payload.inheritance),
            "grants": len(payload.grants),
        }
    finally:
        driver.close()


@app.get("/api/v1/iam/actors/{actor_urn}/effective-permissions")
def effective_permissions(
    actor_urn: str,
    service: Annotated[IAMService, Depends(get_iam_service)],
    driver: Annotated[Driver, Depends(get_driver)],
) -> dict[str, object]:
    """Return effective permissions for an actor."""
    try:
        permissions = service.get_effective_permissions(actor_urn)
        return {
            "actor_urn": actor_urn,
            "permissions": permissions,
        }
    finally:
        driver.close()


@app.get("/api/v1/iam/paths")
def access_paths(
    actor_urn: str,
    resource_urn: str,
    service: Annotated[IAMService, Depends(get_iam_service)],
    driver: Annotated[Driver, Depends(get_driver)],
) -> dict[str, object]:
    """Explain role inheritance paths to a resource."""
    try:
        paths = service.get_role_inheritance_paths(
            actor_urn,
            resource_urn,
        )
        return {
            "actor_urn": actor_urn,
            "resource_urn": resource_urn,
            "paths": paths,
        }
    finally:
        driver.close()


@app.get("/api/v1/iam/conflicts/toxic-combinations")
def toxic_combinations(
    rule_a: str,
    rule_b: str,
    driver: Annotated[Driver, Depends(get_driver)],
) -> ToxicCombinationResponse:
    """Find actors whose roles grant both requested actions."""
    query = """
    MATCH (a:Actor)-[:ASSIGNED_TO]->(assigned:Role)
    MATCH (assigned)-[:INHERITS_FROM*0..]->(effective:Role)
    MATCH (effective)-[g1:GRANTS]->(resource1:Resource)
    MATCH (a)-[:ASSIGNED_TO]->(assigned2:Role)
    MATCH (assigned2)-[:INHERITS_FROM*0..]->(effective2:Role)
    MATCH (effective2)-[g2:GRANTS]->(resource2:Resource)
    WHERE g1.action = $rule_a
      AND g2.action = $rule_b
      AND resource1.urn <> resource2.urn
    RETURN DISTINCT
        a.urn AS actor_urn,
        resource1.urn AS resource_a,
        g1.action AS action_a,
        resource2.urn AS resource_b,
        g2.action AS action_b
    ORDER BY actor_urn, resource_a, resource_b
    """

    try:
        with driver.session(database=NEO4J_DATABASE) as session:
            result = session.run(
                query,
                rule_a=rule_a,
                rule_b=rule_b,
            )
            matches = [
                {
                    "actor_urn": record["actor_urn"],
                    "resource_a": record["resource_a"],
                    "action_a": record["action_a"],
                    "resource_b": record["resource_b"],
                    "action_b": record["action_b"],
                }
                for record in result
            ]

        return ToxicCombinationResponse(
            rule_a=rule_a,
            rule_b=rule_b,
            matches=matches,
        )
    finally:
        driver.close()
