import ipaddress
import socket
from collections.abc import Iterator
from pathlib import Path
from typing import Any, NoReturn
from urllib.parse import urlsplit

from langchain_community.document_loaders import WebBaseLoader
from langchain_core.documents import Document
from requests import HTTPError, RequestException, Response, Session

from app.rag.loaders.base import BaseLoader
from app.utils.logger import get_logger

logger = get_logger(__name__)


class _NoRedirectSession(Session):
    def __init__(self) -> None:
        super().__init__()
        self.trust_env = False

    def get(self, url: str, **kwargs: Any) -> Response:
        kwargs["allow_redirects"] = False
        response = super().get(url, **kwargs)
        if 300 <= response.status_code < 400:
            response.close()
            raise HTTPError("URL redirects are not allowed.")
        return response


def _create_web_loader(url: str) -> WebBaseLoader:
    return WebBaseLoader(
        web_paths=(url,),
        session=_NoRedirectSession(),
        requests_kwargs={"timeout": (3.05, 15)},
        raise_for_status=True,
        trust_env=False,
    )


def _raise_sanitized_request_error(error: RequestException) -> NoReturn:
    logger.warning(
        "URL ingestion request failed: exception_type=%s",
        type(error).__name__,
    )
    raise RuntimeError(f"URL request failed ({type(error).__name__}).") from None


class URLLoader(BaseLoader):
    def load(
        self,
        source: str,
        *,
        metadata: dict[str, object] | None = None,
    ) -> list[Document]:
        normalized_source = self._validate_source(source)

        loader = _create_web_loader(normalized_source)
        try:
            documents = loader.load()
        except RequestException as error:
            _raise_sanitized_request_error(error)

        source_metadata = metadata or {}

        for document in documents:
            self._add_document_metadata(
                document,
                source_metadata,
                normalized_source,
            )

        result = documents

        return result

    def lazy_load(
        self,
        source: str,
        *,
        metadata: dict[str, object] | None = None,
    ) -> Iterator[Document]:
        normalized_source = self._validate_source(source)

        loader = _create_web_loader(normalized_source)
        source_metadata = metadata or {}

        try:
            for document in loader.lazy_load():
                self._add_document_metadata(
                    document,
                    source_metadata,
                    normalized_source,
                )
                yield document
        except RequestException as error:
            _raise_sanitized_request_error(error)

    @staticmethod
    def _validate_source(source: str) -> str:
        normalized_source = source.strip()
        parsed_url = urlsplit(normalized_source)

        if (
            parsed_url.scheme not in ("http", "https")
            or not parsed_url.hostname
            or parsed_url.username is not None
            or parsed_url.password is not None
        ):
            raise ValueError(
                "URL must be HTTP(S), include a host, and not include credentials."
            )

        hostname = parsed_url.hostname.rstrip(".")
        try:
            port = parsed_url.port
            if port is None:
                port = 443 if parsed_url.scheme == "https" else 80
            addresses = {
                ipaddress.ip_address(address_info[4][0].split("%", 1)[0])
                for address_info in socket.getaddrinfo(hostname, port)
            }
        except (OSError, ValueError) as error:
            raise ValueError(f"Could not validate URL host: {hostname}") from error

        if not addresses or any(not address.is_global for address in addresses):
            raise ValueError("URL host must resolve only to public IP addresses.")

        return normalized_source

    @staticmethod
    def _add_document_metadata(
        document: Document,
        metadata: dict[str, object],
        normalized_source: str,
    ) -> None:
        existing_metadata = document.metadata.copy()

        merged_metadata = {
            **existing_metadata,
            **metadata,
            "source_type": "url",
        }

        parsed_url = urlsplit(normalized_source)
        if not merged_metadata.get("file_name"):
            merged_metadata["file_name"] = (
                Path(parsed_url.path).name or parsed_url.hostname or "Unknown source"
            )

        if not merged_metadata.get("url"):
            merged_metadata["url"] = (
                existing_metadata.get("source") or normalized_source
            )

        document.metadata = merged_metadata


def test_lazy_load() -> None:
    """Test URLLoader.lazy_load() independently."""
    source = "https://example.com"

    logger.info("Testing URLLoader.lazy_load() with URL: %s", source)

    loader = URLLoader()
    documents = loader.lazy_load(
        source,
        metadata={"test_run": True},
    )

    first_document = next(documents, None)

    if first_document is None:
        logger.info("lazy_load() completed without yielding documents.")
        return

    logger.info("lazy_load() successfully yielded a document.")
    logger.info("First document metadata: %s", first_document.metadata)
    logger.info(
        "Content preview: %s",
        first_document.page_content[:200],
    )


if __name__ == "__main__":
    # test_load()
    test_lazy_load()
