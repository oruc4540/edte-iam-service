
from src.graph.iam_repository import IAMRepository
from src.models.domain import Actor, PermissionGrant, ResourceRef, Role


class IAMService:
    """Coordinate IAM operations and resolve effective permissions."""

    def __init__(self, repository: IAMRepository) -> None:
        self.repository = repository

    def register_actor(self, actor: Actor) -> None:
        """Create or update an actor."""
        self.repository.upsert_actor(actor)

    def register_role(self, role: Role) -> None:
        """Create or update a role."""
        self.repository.upsert_role(role)

    def register_resource(self, resource: ResourceRef) -> None:
        """Create or update a resource."""
        self.repository.upsert_resource(resource)

    def assign_role(self, actor_urn: str, role_urn: str) -> None:
        """Assign a role to an actor."""
        self.repository.assign_role(actor_urn, role_urn)

    def revoke_role(self, actor_urn: str, role_urn: str) -> None:
        """Revoke a role assignment from an actor."""
        self.repository.revoke_role(actor_urn, role_urn)

    def add_role_inheritance(
        self,
        child_role_urn: str,
        parent_role_urn: str,
    ) -> None:
        """Make a role inherit permissions from another role."""
        self.repository.add_role_inheritance(
            child_role_urn,
            parent_role_urn,
        )

    def grant_permission(self, grant: PermissionGrant) -> None:
        """Grant a permission through a role."""
        self.repository.grant_permission(grant)

    def get_effective_permissions(self, actor_urn: str) -> list[dict[str, str]]:
        """Resolve permissions granted directly or through inherited roles."""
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
        """Explain role inheritance paths from an actor to a resource."""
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
        """Return role inheritance cycles without looping indefinitely."""
        query = """
        MATCH path = (start:Role)-[:INHERITS_FROM*1..]->(start)
        RETURN DISTINCT [node IN nodes(path) | node.urn] AS cycle
        """

        with self.repository.driver.session(
            database=self.repository.database
        ) as session:
            result = session.run(query)
            return [record["cycle"] for record in result]
