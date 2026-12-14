from enum import StrEnum
from pathlib import Path


class VectorStoreBackend(StrEnum):
    qdrant = "qdrant"
    chroma = "chroma"


PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPLOADS_DIR = PROJECT_ROOT / "uploads"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
LOGS_DIR = PROJECT_ROOT / "logs"
