

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from typing import Annotated, cast

from fastapi import Depends, FastAPI
from neo4j import Driver
from pydantic import BaseModel

from src.config import NEO4J_DATABASE
from src.graph.driver import create_driver
from src.graph.iam_repository import IAMRepository
from src.schemas.iam_schemas import IAMIngestRequest
from src.services.iam_service import IAMService


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Manage the Neo4j driver for the application lifetime."""
    driver = create_driver()

    try:
        driver.verify_connectivity()
        application.state.neo4j_driver = driver
        yield
    finally:
        driver.close()


app = FastAPI(
    title="EDTE Identity and Entitlement Resolver",
    version="0.1.0",
    description="Team 2 Security and IAM REST API.",
    lifespan=lifespan,
)


class ToxicCombinationResponse(BaseModel):
    """Permissions found for a requested combination of actions."""

    rule_a: str
    rule_b: str
    matches: list[dict[str, str]]


def get_driver() -> Driver:
    """Return the application's shared Neo4j driver."""
    return cast(Driver, app.state.neo4j_driver)


def get_iam_service(
    driver: Annotated[Driver, Depends(get_driver)],
) -> IAMService:
    """Build the IAM service using the shared Neo4j driver."""
    return IAMService(IAMRepository(driver, NEO4J_DATABASE))


@app.get("/health")
def health_check() -> dict[str, str]:
    """Check API availability."""
    return {"status": "ok"}


@app.delete("/api/v1/iam/actors/{actor_urn}/roles/{role_urn}")
def revoke_role(
    actor_urn: str,
    role_urn: str,
    service: Annotated[IAMService, Depends(get_iam_service)],
) -> dict[str, str]:
    """Revoke a role assignment from an actor."""
    service.revoke_role(actor_urn, role_urn)
    return {
        "message": "Role assignment revoked successfully",
        "actor_urn": actor_urn,
        "role_urn": role_urn,
    }


@app.post("/api/v1/iam/ingest")
def ingest_iam(
    payload: IAMIngestRequest,
    service: Annotated[IAMService, Depends(get_iam_service)],
) -> dict[str, int]:
    """Ingest IAM entities and relationships."""
    return service.ingest_configuration(payload)


@app.get("/api/v1/iam/actors/{actor_urn}/effective-permissions")
def effective_permissions(
    actor_urn: str,
    service: Annotated[IAMService, Depends(get_iam_service)],
) -> dict[str, object]:
    """Return effective permissions for an actor."""
    permissions = service.get_effective_permissions(actor_urn)
    return {
        "actor_urn": actor_urn,
        "permissions": permissions,
    }


@app.get("/api/v1/iam/paths")
def access_paths(
    actor_urn: str,
    resource_urn: str,
    service: Annotated[IAMService, Depends(get_iam_service)],
) -> dict[str, object]:
    """Explain role inheritance paths to a resource."""
    paths = service.get_role_inheritance_paths(actor_urn, resource_urn)
    return {
        "actor_urn": actor_urn,
        "resource_urn": resource_urn,
        "paths": paths,
    }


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

    with driver.session(database=NEO4J_DATABASE) as session:
        result = session.run(query, rule_a=rule_a, rule_b=rule_b)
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

