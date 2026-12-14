from app.config.settings import settings
from app.storage.base import Storage, StorageName
from app.storage.cloudinary import CloudinaryStorage
from app.storage.filesystem import FileSystemStorage


def get_storage(storage_name: StorageName | str) -> Storage:
    """Return the storage implementation configured for a named data area."""

    try:
        StorageName(storage_name)
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Unknown storage area: {storage_name}") from error

    cloudinary_values = (
        settings.cloudinary_cloud_name.strip(),
        settings.cloudinary_api_key.strip(),
        settings.cloudinary_api_secret.get_secret_value().strip()
        if settings.cloudinary_api_secret is not None
        else "",
    )
    if any(cloudinary_values) and not all(cloudinary_values):
        raise ValueError("Cloudinary storage configuration is incomplete.")

    if all(cloudinary_values):
        return CloudinaryStorage(
            cloud_name=cloudinary_values[0],
            api_key=cloudinary_values[1],
            api_secret=cloudinary_values[2],
            public_id_prefix="docspace-rag/uploads",
        )

    return FileSystemStorage(settings.uploads_dir)
