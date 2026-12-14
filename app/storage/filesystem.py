from pathlib import Path, PurePosixPath, PureWindowsPath

from app.storage.base import Storage


class FileSystemStorage(Storage):
    """Store files under one local directory using relative storage keys."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def save(self, storage_id: str, file_data: bytes) -> Path:
        destination = self.get_by_id(storage_id)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(file_data)
        return destination

    def get_by_id(self, storage_id: str) -> Path:
        normalized_id = storage_id.replace("\\", "/")
        relative_path = PurePosixPath(normalized_id)

        if (
            relative_path.is_absolute()
            or PureWindowsPath(storage_id).is_absolute()
            or PureWindowsPath(storage_id).drive
            or not relative_path.parts
            or any(part in {".", ".."} for part in relative_path.parts)
        ):
            raise ValueError("Invalid storage key.")

        resolved_path = self.root.joinpath(*relative_path.parts).resolve()
        if not resolved_path.is_relative_to(self.root):
            raise ValueError("Storage key resolves outside the storage directory.")

        return resolved_path

    def get_all(self) -> list[str]:
        if not self.root.exists():
            return []

        storage_ids = []
        for path in self.root.rglob("*"):
            if path.is_file():
                resolved_path = path.resolve()
                if resolved_path.is_relative_to(self.root):
                    storage_ids.append(path.relative_to(self.root).as_posix())

        return sorted(storage_ids)

    def update_by_id(self, storage_id: str, file_data: bytes) -> Path:
        destination = self.get_by_id(storage_id)
        if not destination.is_file():
            raise FileNotFoundError(storage_id)

        destination.write_bytes(file_data)
        return destination

    def delete_by_id(self, storage_id: str) -> None:
        self.get_by_id(storage_id).unlink(missing_ok=True)
