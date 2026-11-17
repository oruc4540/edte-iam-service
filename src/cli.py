
import argparse
import sys
from pathlib import Path

from src.config import NEO4J_DATABASE
from src.graph.driver import create_driver
from src.graph.iam_repository import IAMRepository
from src.ingestion.runner import ingest_csv_directory, ingest_json_file
from src.services.iam_service import IAMService


def audit_actor(actor_urn: str) -> None:
    driver = create_driver()

    try:
        driver.verify_connectivity()
        repository = IAMRepository(driver, NEO4J_DATABASE)
        service = IAMService(repository)

        permissions = service.get_effective_permissions(actor_urn)

        print(f"Effective permissions for {actor_urn}:")

        if not permissions:
            print("No effective permissions found.")
            return

        for permission in permissions:
            print(permission)

    finally:
        driver.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Identity and Entitlement Management CLI"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    ingest_parser = subparsers.add_parser(
        "ingest-iam",
        help="Ingest IAM configuration into Neo4j",
    )

    ingest_parser.add_argument(
        "--format",
        choices=["json", "csv"],
        required=True,
    )
    ingest_parser.add_argument(
        "--path",
        type=Path,
        required=True,
    )

    audit_parser = subparsers.add_parser(
        "audit-actor",
        help="Show an actor's effective permissions",
    )
    audit_parser.add_argument(
        "--urn",
        required=True,
        help="Canonical actor URN",
    )

    args = parser.parse_args()

    try:
        if args.command == "ingest-iam":
            if args.format == "json":
                result = ingest_json_file(args.path)
            else:
                result = ingest_csv_directory(args.path)

            print("IAM INGESTION SUCCESSFUL")
            for category, count in result.items():
                print(f"{category.capitalize()}: {count}")

        elif args.command == "audit-actor":
            audit_actor(args.urn)

    except (ValueError, OSError, RuntimeError) as exc:
        print(f"COMMAND FAILED: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
