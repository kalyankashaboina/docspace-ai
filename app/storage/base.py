from abc import ABC, abstractmethod
from enum import StrEnum
from pathlib import Path


class StorageName(StrEnum):
    UPLOADS = "uploads"
    ARTIFACTS = "artifacts"


class Storage(ABC):
    """Common file operations exposed by each configured storage area."""

    @abstractmethod
    def save(self, storage_id: str, file_data: bytes) -> Path:
        """Create or replace a stored file."""

    @abstractmethod
    def get_by_id(self, storage_id: str) -> Path:
        """Resolve a stored file by its storage key."""

    @abstractmethod
    def get_all(self) -> list[str]:
        """List storage keys for all files in this storage area."""

    @abstractmethod
    def update_by_id(self, storage_id: str, file_data: bytes) -> Path:
        """Replace an existing stored file."""

    @abstractmethod
    def delete_by_id(self, storage_id: str) -> None:
        """Delete a stored file if it exists."""
