
from pathlib import Path

from src.config import NEO4J_DATABASE
from src.graph.driver import create_driver
from src.graph.iam_repository import IAMRepository
from src.ingestion.csv_loader import load_iam_csv
from src.ingestion.json_loader import load_iam_json
from src.services.iam_service import IAMService


def _ingest_payload(payload: object) -> dict[str, int]:
    driver = create_driver()

    try:
        driver.verify_connectivity()
        repository = IAMRepository(driver, NEO4J_DATABASE)
        service = IAMService(repository)
        return service.ingest_configuration(payload)  # type: ignore[arg-type]
    finally:
        driver.close()


def ingest_json_file(file_path: Path) -> dict[str, int]:
    payload = load_iam_json(file_path)
    return _ingest_payload(payload)


def ingest_csv_directory(directory: Path) -> dict[str, int]:
    payload = load_iam_csv(directory)
    return _ingest_payload(payload)
