from app.config.settings import settings
from app.storage.base import Storage, StorageName
from app.storage.filesystem import FileSystemStorage


def get_storage(storage_name: StorageName | str) -> Storage:
    """Return the storage implementation configured for a named data area."""

    roots = {
        StorageName.UPLOADS: settings.uploads_dir,
        StorageName.ARTIFACTS: settings.artifacts_dir,
    }

    try:
        root = roots[StorageName(storage_name)]
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Unknown storage area: {storage_name}") from error

    return FileSystemStorage(root)
