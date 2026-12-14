from __future__ import annotations

import hashlib
import io
import os
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath

import cloudinary
import httpx
from cloudinary.utils import cloudinary_url, download_zip_url

from app.storage.base import Storage

MAX_STORED_FILE_BYTES = 50 * 1024 * 1024
MAX_CLOUDINARY_ARCHIVE_BYTES = 55 * 1024 * 1024


class CloudinaryStorage(Storage):
    """Store document files as signed Cloudinary raw resources."""

    def __init__(
        self,
        *,
        cloud_name: str,
        api_key: str,
        api_secret: str,
        public_id_prefix: str,
        cache_root: Path | None = None,
    ) -> None:
        self.cloud_name = cloud_name
        self.api_key = api_key
        self.api_secret = api_secret
        self.public_id_prefix = public_id_prefix.strip("/")
        self.cache_root = (
            cache_root or Path(tempfile.gettempdir()) / "rag-standalone-cloudinary"
        ).resolve()
        self.cache_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if os.name != "nt":
            self.cache_root.chmod(0o700)

    @staticmethod
    def _write_cache_file(cache_path: Path, file_data: bytes) -> None:
        cache_path.write_bytes(file_data)
        if os.name != "nt":
            cache_path.chmod(0o600)

    def _validate_storage_id(self, storage_id: str) -> str:
        normalized = storage_id.replace("\\", "/").strip("/")
        relative = PurePosixPath(normalized)
        if (
            not normalized
            or relative.is_absolute()
            or any(part in {"", ".", ".."} for part in relative.parts)
        ):
            raise ValueError("Invalid storage key.")
        return relative.as_posix()

    def _public_id(self, storage_id: str) -> str:
        return f"{self.public_id_prefix}/{self._validate_storage_id(storage_id)}"

    def _cache_path(self, storage_id: str) -> Path:
        normalized_id = self._validate_storage_id(storage_id)
        suffix = PurePosixPath(normalized_id).suffix
        digest = hashlib.sha256(self._public_id(normalized_id).encode()).hexdigest()
        return self.cache_root / f"{digest}{suffix}"

    def _delivery_url(self, storage_id: str) -> str:
        cloudinary.config(
            cloud_name=self.cloud_name,
            api_key=self.api_key,
            api_secret=self.api_secret,
            secure=True,
        )
        url, _ = cloudinary_url(
            self._public_id(storage_id),
            resource_type="raw",
            type="upload",
            secure=True,
            sign_url=True,
        )
        return url

    def _download_archive_url(self, storage_id: str) -> str:
        cloudinary.config(
            cloud_name=self.cloud_name,
            api_key=self.api_key,
            api_secret=self.api_secret,
            secure=True,
        )
        return download_zip_url(
            public_ids=[self._public_id(storage_id)],
            resource_type="raw",
            type="upload",
        )

    def _extract_archive_file(self, archive_data: bytes, storage_id: str) -> bytes:
        with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
            files = [member for member in archive.infolist() if not member.is_dir()]
            if len(files) != 1:
                raise FileNotFoundError(
                    f"Expected one file in Cloudinary archive: {storage_id}"
                )

            member = files[0]
            if member.file_size > MAX_STORED_FILE_BYTES:
                raise ValueError("Downloaded Cloudinary file is too large.")

            with archive.open(member) as source:
                file_data = source.read(MAX_STORED_FILE_BYTES + 1)
            if len(file_data) > MAX_STORED_FILE_BYTES:
                raise ValueError("Downloaded Cloudinary file is too large.")
            return file_data

    @staticmethod
    def _read_limited_response(
        response: httpx.Response,
        *,
        maximum_bytes: int,
    ) -> bytes:
        chunks: list[bytes] = []
        total_bytes = 0
        for chunk in response.iter_bytes():
            total_bytes += len(chunk)
            if total_bytes > maximum_bytes:
                raise ValueError("Downloaded Cloudinary response is too large.")
            chunks.append(chunk)
        return b"".join(chunks)

    def _download(self, url: str, *, maximum_bytes: int) -> bytes:
        with httpx.Client(timeout=30, follow_redirects=True) as client:
            with client.stream("GET", url, timeout=60) as response:
                response.raise_for_status()
                return self._read_limited_response(
                    response,
                    maximum_bytes=maximum_bytes,
                )

    def _signature(self, timestamp: str, public_id: str) -> str:
        message = f"public_id={public_id}&timestamp={timestamp}{self.api_secret}"
        return hashlib.sha1(message.encode("utf-8")).hexdigest()

    def save(self, storage_id: str, file_data: bytes) -> Path:
        if len(file_data) > MAX_STORED_FILE_BYTES:
            raise ValueError("Document file is too large.")

        public_id = self._public_id(storage_id)
        timestamp = str(int(time.time()))
        with httpx.Client(timeout=30) as client:
            response = client.post(
                f"https://api.cloudinary.com/v1_1/{self.cloud_name}/raw/upload",
                data={
                    "public_id": public_id,
                    "timestamp": timestamp,
                    "api_key": self.api_key,
                    "signature": self._signature(timestamp, public_id),
                },
                files={"file": ("upload", file_data)},
            )
            response.raise_for_status()
            payload = response.json()

        if not payload.get("secure_url"):
            raise RuntimeError("Cloudinary upload did not return a secure URL.")

        cache_path = self._cache_path(storage_id)
        self._write_cache_file(cache_path, file_data)
        return cache_path

    def get_by_id(self, storage_id: str) -> Path:
        cache_path = self._cache_path(storage_id)
        if cache_path.is_file():
            return cache_path

        try:
            file_data = self._download(
                self._delivery_url(storage_id),
                maximum_bytes=MAX_STORED_FILE_BYTES,
            )
        except httpx.HTTPStatusError:
            archive_data = self._download(
                self._download_archive_url(storage_id),
                maximum_bytes=MAX_CLOUDINARY_ARCHIVE_BYTES,
            )
            file_data = self._extract_archive_file(archive_data, storage_id)

        if not file_data:
            raise FileNotFoundError(storage_id)

        self._write_cache_file(cache_path, file_data)
        return cache_path

    def get_all(self) -> list[str]:
        raise NotImplementedError(
            "CloudinaryStorage does not support unbounded remote key listing."
        )

    def update_by_id(self, storage_id: str, file_data: bytes) -> Path:
        return self.save(storage_id, file_data)

    def delete_by_id(self, storage_id: str) -> None:
        public_id = self._public_id(storage_id)
        with httpx.Client(timeout=30) as client:
            response = client.delete(
                f"https://api.cloudinary.com/v1_1/{self.cloud_name}/resources/raw/upload",
                auth=(self.api_key, self.api_secret),
                params={"public_ids": public_id, "invalidate": "true"},
            )
            response.raise_for_status()
        self._cache_path(storage_id).unlink(missing_ok=True)
