
from neo4j import Driver

from src.models.domain import Actor, PermissionGrant, ResourceRef, Role


class IAMRepository:
    """Store and manage IAM entities in the Neo4j knowledge graph."""

    def __init__(self, driver: Driver, database: str) -> None:
        self.driver = driver
        self.database = database

    def upsert_actor(self, actor: Actor) -> None:
        """Create an actor or update its properties."""
        query = """
        MERGE (a:Actor {urn: $urn})
        SET a.name = $name,
            a.department = $department
        """
        with self.driver.session(database=self.database) as session:
            session.run(
                query,
                urn=actor.urn,
                name=actor.name,
                department=actor.department,
            ).consume()

    def upsert_role(self, role: Role) -> None:
        """Create a role or update its properties."""
        query = """
        MERGE (r:Role {urn: $urn})
        SET r.name = $name
        """
        with self.driver.session(database=self.database) as session:
            session.run(
                query,
                urn=role.urn,
                name=role.name,
            ).consume()

    def upsert_resource(self, resource: ResourceRef) -> None:
        """Create or update a reference to a protected resource."""
        query = """
        MERGE (r:Resource {urn: $urn})
        SET r.name = $name
        """
        with self.driver.session(database=self.database) as session:
            session.run(
                query,
                urn=resource.urn,
                name=resource.name,
            ).consume()

    def assign_role(self, actor_urn: str, role_urn: str) -> None:
        """Assign an existing role to an existing actor."""
        query = """
        MATCH (a:Actor {urn: $actor_urn})
        MATCH (r:Role {urn: $role_urn})
        MERGE (a)-[:ASSIGNED_TO]->(r)
        """
        with self.driver.session(database=self.database) as session:
            session.run(
                query,
                actor_urn=actor_urn,
                role_urn=role_urn,
            ).consume()

    def add_role_inheritance(
        self,
        child_role_urn: str,
        parent_role_urn: str,
    ) -> None:
        """Make a child role inherit permissions from a parent role."""
        query = """
        MATCH (child:Role {urn: $child_urn})
        MATCH (parent:Role {urn: $parent_urn})
        MERGE (child)-[:INHERITS_FROM]->(parent)
        """
        with self.driver.session(database=self.database) as session:
            session.run(
                query,
                child_urn=child_role_urn,
                parent_urn=parent_role_urn,
            ).consume()

    def grant_permission(self, grant: PermissionGrant) -> None:
        """Grant an action on a resource through a role."""
        query = """
        MATCH (role:Role {urn: $role_urn})
        MATCH (resource:Resource {urn: $resource_urn})
        MERGE (role)-[g:GRANTS {action: $action}]->(resource)
        """
        with self.driver.session(database=self.database) as session:
            session.run(
                query,
                role_urn=grant.role_urn,
                resource_urn=grant.resource_urn,
                action=grant.action.value,
            ).consume()
    def revoke_role(self, actor_urn: str, role_urn: str) -> None:
        """Remove a role assignment from an actor."""
        query = """
        MATCH (a:Actor {urn: $actor_urn})
              -[r:ASSIGNED_TO]->
              (role:Role {urn: $role_urn})
        DELETE r
        """
        with self.driver.session(database=self.database) as session:
            session.run(
                query,
                actor_urn=actor_urn,
                role_urn=role_urn,
            ).consume()