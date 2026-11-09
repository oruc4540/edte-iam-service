
from neo4j import Driver, GraphDatabase

from src.config import (
    NEO4J_DATABASE,
    NEO4J_PASSWORD,
    NEO4J_URI,
    NEO4J_USERNAME,
)


def create_driver() -> Driver:
    """Create a Neo4j driver using the configured credentials."""
    return GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD),
    )


def verify_connection() -> None:
    """Verify connectivity and execute a simple database query."""
    with create_driver() as driver:
        driver.verify_connectivity()

        with driver.session(database=NEO4J_DATABASE) as session:
            result = session.run("RETURN 1 AS connection_test")
            record = result.single()

            if record is None or record["connection_test"] != 1:
                raise RuntimeError("Neo4j connection test failed")

            print("Connected to Neo4j successfully!")
