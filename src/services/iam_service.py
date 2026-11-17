
from src.graph.iam_repository import IAMRepository
from src.models.domain import Actor, PermissionGrant, ResourceRef, Role
from src.schemas.iam_schemas import IAMIngestRequest


class IAMService:
    """Coordinate IAM operations and resolve effective permissions."""

    def __init__(self, repository: IAMRepository) -> None:
        self.repository = repository

    def register_actor(self, actor: Actor) -> None:
        self.repository.upsert_actor(actor)

    def register_role(self, role: Role) -> None:
        self.repository.upsert_role(role)

    def register_resource(self, resource: ResourceRef) -> None:
        self.repository.upsert_resource(resource)

    def assign_role(self, actor_urn: str, role_urn: str) -> None:
        self.repository.assign_role(actor_urn, role_urn)

    def revoke_role(self, actor_urn: str, role_urn: str) -> None:
        self.repository.revoke_role(actor_urn, role_urn)

    def add_role_inheritance(
        self,
        child_role_urn: str,
        parent_role_urn: str,
    ) -> None:
        self.repository.add_role_inheritance(
            child_role_urn,
            parent_role_urn,
        )

    def grant_permission(self, grant: PermissionGrant) -> None:
        self.repository.grant_permission(grant)

    def ingest_configuration(
        self,
        payload: IAMIngestRequest,
    ) -> dict[str, int]:
        """Ingest a complete IAM configuration into Neo4j."""
        for actor in payload.actors:
            self.register_actor(actor)

        for role in payload.roles:
            self.register_role(role)

        for resource in payload.resources:
            self.register_resource(resource)

        for assignment in payload.assignments:
            self.assign_role(
                assignment.actor_urn,
                assignment.role_urn,
            )

        for relationship in payload.inheritance:
            self.add_role_inheritance(
                relationship.child_role_urn,
                relationship.parent_role_urn,
            )

        for grant in payload.grants:
            self.grant_permission(grant)

        return {
            "actors": len(payload.actors),
            "roles": len(payload.roles),
            "resources": len(payload.resources),
            "assignments": len(payload.assignments),
            "inheritance": len(payload.inheritance),
            "grants": len(payload.grants),
        }

    def get_effective_permissions(
        self,
        actor_urn: str,
    ) -> list[dict[str, str]]:
        query = """
        MATCH (a:Actor {urn: $actor_urn})-[:ASSIGNED_TO]->(assigned:Role)
        MATCH path = (assigned)-[:INHERITS_FROM*0..]->(effective:Role)
        MATCH (effective)-[g:GRANTS]->(resource:Resource)
        RETURN DISTINCT
            effective.urn AS role_urn,
            resource.urn AS resource_urn,
            resource.name AS resource_name,
            g.action AS action
        ORDER BY resource.urn, g.action
        """

        with self.repository.driver.session(
            database=self.repository.database
        ) as session:
            result = session.run(query, actor_urn=actor_urn)
            return [
                {
                    "role_urn": record["role_urn"],
                    "resource_urn": record["resource_urn"],
                    "resource_name": record["resource_name"],
                    "action": record["action"],
                }
                for record in result
            ]

    def get_role_inheritance_paths(
        self,
        actor_urn: str,
        resource_urn: str,
    ) -> list[list[str]]:
        query = """
        MATCH (a:Actor {urn: $actor_urn})-[:ASSIGNED_TO]->(assigned:Role)
        MATCH path = (assigned)-[:INHERITS_FROM*0..]->(effective:Role)
        MATCH (effective)-[:GRANTS]->(resource:Resource {urn: $resource_urn})
        RETURN DISTINCT [node IN nodes(path) | node.urn] AS role_path
        ORDER BY role_path
        """

        with self.repository.driver.session(
            database=self.repository.database
        ) as session:
            result = session.run(
                query,
                actor_urn=actor_urn,
                resource_urn=resource_urn,
            )
            return [record["role_path"] for record in result]

    def detect_role_cycles(self) -> list[list[str]]:
        query = """
        MATCH path = (start:Role)-[:INHERITS_FROM*1..]->(start)
        RETURN DISTINCT [node IN nodes(path) | node.urn] AS cycle
        """

        with self.repository.driver.session(
            database=self.repository.database
        ) as session:
            result = session.run(query)
            return [record["cycle"] for record in result]
