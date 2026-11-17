from src.services.iam_service import IAMService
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
def test_effective_permissions_through_five_inheritance_levels() -> None:
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD),
    )

    actor_urn = "urn:actor:test_deep_inheritance"
    resource_urn = "urn:resource:test_db:table:deep_records"

    role_urns = [
        f"urn:role:test_deep_level_{level}"
        for level in range(1, 7)
    ]

    try:
        driver.verify_connectivity()
        repo = IAMRepository(driver, NEO4J_DATABASE)
        service = IAMService(repo)

        actor = Actor(
            urn=actor_urn,
            name="Deep Inheritance User",
            department="Testing",
        )
        resource = ResourceRef(
            urn=resource_urn,
            name="deep_records",
        )

        repo.upsert_actor(actor)
        repo.upsert_resource(resource)

        for level, role_urn in enumerate(role_urns, start=1):
            repo.upsert_role(
                Role(
                    urn=role_urn,
                    name=f"Test Deep Level {level}",
                )
            )

        repo.assign_role(actor_urn, role_urns[0])

        for child, parent in zip(role_urns, role_urns[1:]):
            repo.add_role_inheritance(child, parent)

        repo.grant_permission(
            PermissionGrant(
                role_urn=role_urns[-1],
                resource_urn=resource_urn,
                action=PermissionAction.READ,
            )
        )

        permissions = service.get_effective_permissions(actor_urn)

        assert len(permissions) == 1
        assert permissions[0]["resource_urn"] == resource_urn
        assert permissions[0]["action"] == "READ"
        assert permissions[0]["role_urn"] == role_urns[-1]

    finally:
        try:
            with driver.session(database=NEO4J_DATABASE) as session:
                session.run(
                    """
                    MATCH (n)
                    WHERE n.urn IN $urns
                    DETACH DELETE n
                    """,
                    urns=[actor_urn, resource_urn, *role_urns],
                ).consume()
        finally:
            driver.close()
def test_detect_role_cycles() -> None:
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD),
    )

    role_urns = [
        "urn:role:test_cycle_a",
        "urn:role:test_cycle_b",
        "urn:role:test_cycle_c",
    ]

    try:
        driver.verify_connectivity()
        repo = IAMRepository(driver, NEO4J_DATABASE)
        service = IAMService(repo)

        for index, role_urn in enumerate(role_urns):
            repo.upsert_role(
                Role(
                    urn=role_urn,
                    name=f"Cycle Test Role {index}",
                )
            )

        repo.add_role_inheritance(role_urns[0], role_urns[1])
        repo.add_role_inheritance(role_urns[1], role_urns[2])
        repo.add_role_inheritance(role_urns[2], role_urns[0])

        cycles = service.detect_role_cycles()

        assert cycles
        assert any(
            set(cycle[:-1]) == set(role_urns)
            for cycle in cycles
        )

    finally:
        try:
            with driver.session(database=NEO4J_DATABASE) as session:
                session.run(
                    """
                    MATCH (n)
                    WHERE n.urn IN $urns
                    DETACH DELETE n
                    """,
                    urns=role_urns,
                ).consume()
        finally:
            driver.close()
def test_revoking_role_removes_inherited_permissions() -> None:
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD),
    )

    actor_urn = "urn:actor:test_revocation"
    resource_urn = "urn:resource:test_db:table:revocation_records"
    role_urns = [
        "urn:role:test_revocation_child",
        "urn:role:test_revocation_parent",
    ]

    try:
        driver.verify_connectivity()
        repo = IAMRepository(driver, NEO4J_DATABASE)
        service = IAMService(repo)

        repo.upsert_actor(
            Actor(
                urn=actor_urn,
                name="Revocation Test User",
                department="Testing",
            )
        )
        repo.upsert_resource(
            ResourceRef(
                urn=resource_urn,
                name="revocation_records",
            )
        )

        for index, role_urn in enumerate(role_urns):
            repo.upsert_role(
                Role(
                    urn=role_urn,
                    name=f"Revocation Test Role {index}",
                )
            )

        repo.assign_role(actor_urn, role_urns[0])
        repo.add_role_inheritance(role_urns[0], role_urns[1])

        repo.grant_permission(
            PermissionGrant(
                role_urn=role_urns[1],
                resource_urn=resource_urn,
                action=PermissionAction.READ,
            )
        )

        permissions_before = service.get_effective_permissions(actor_urn)

        assert len(permissions_before) == 1
        assert permissions_before[0]["resource_urn"] == resource_urn

        service.revoke_role(actor_urn, role_urns[0])

        permissions_after = service.get_effective_permissions(actor_urn)

        assert permissions_after == []

    finally:
        try:
            with driver.session(database=NEO4J_DATABASE) as session:
                session.run(
                    """
                    MATCH (n)
                    WHERE n.urn IN $urns
                    DETACH DELETE n
                    """,
                    urns=[actor_urn, resource_urn, *role_urns],
                ).consume()
        finally:
            driver.close()