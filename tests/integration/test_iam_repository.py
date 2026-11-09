
from neo4j import GraphDatabase

from src.config import (
    NEO4J_DATABASE,
    NEO4J_PASSWORD,
    NEO4J_URI,
    NEO4J_USERNAME,
)
from src.graph.iam_repository import IAMRepository
from src.models.domain import (
    Actor,
    PermissionAction,
    PermissionGrant,
    ResourceRef,
    Role,
)


def test_iam_repository_round_trip() -> None:
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD),
    )

    actor_urn = "urn:actor:test_iam_user"
    role_urn = "urn:role:test_iam_role"
    resource_urn = "urn:resource:test_db:table:test_records"

    try:
        driver.verify_connectivity()
        repo = IAMRepository(driver, NEO4J_DATABASE)

        actor = Actor(
            urn=actor_urn,
            name="Test User",
            department="Testing",
        )
        role = Role(
            urn=role_urn,
            name="Test Reader",
        )
        resource = ResourceRef(
            urn=resource_urn,
            name="test_records",
        )

        repo.upsert_actor(actor)
        repo.upsert_role(role)
        repo.upsert_resource(resource)
        repo.assign_role(actor_urn, role_urn)
        repo.grant_permission(
            PermissionGrant(
                role_urn=role_urn,
                resource_urn=resource_urn,
                action=PermissionAction.READ,
            )
        )

        with driver.session(database=NEO4J_DATABASE) as session:
            result = session.run(
                """
                MATCH (a:Actor {urn: $actor_urn})
                      -[:ASSIGNED_TO]->
                      (r:Role {urn: $role_urn})
                      -[g:GRANTS {action: 'READ'}]->
                      (res:Resource {urn: $resource_urn})
                RETURN count(*) AS matches
                """,
                actor_urn=actor_urn,
                role_urn=role_urn,
                resource_urn=resource_urn,
            )
            record = result.single()

            assert record is not None
            assert record["matches"] == 1

    finally:
        try:
            with driver.session(database=NEO4J_DATABASE) as session:
                session.run(
                    """
                    MATCH (n)
                    WHERE n.urn IN $urns
                    DETACH DELETE n
                    """,
                    urns=[
                        actor_urn,
                        role_urn,
                        resource_urn,
                    ],
                ).consume()
        finally:
            driver.close()
