import base64
import io
from collections.abc import Iterator
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage
from PIL import Image, ImageOps

from app.rag.azure_openai import get_vision_llm
from app.rag.loaders.base import BaseLoader


class ImageLoader(BaseLoader):
    SUPPORTED_EXTENSIONS = {
        ".png",
        ".jpg",
        ".jpeg",
        ".bmp",
        ".tif",
        ".tiff",
        ".webp",
    }
    MAX_DIMENSION = 2048
    MAX_FRAMES = 10
    MAX_REQUEST_IMAGE_BYTES = 20 * 1024 * 1024

    def load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> list[Document]:
        path = self._validate_source(source)
        image_urls: list[str] = []
        frame_sizes: list[tuple[int, int]] = []
        total_bytes = 0

        with Image.open(path) as source_image:
            frame_count = getattr(source_image, "n_frames", 1)
            if frame_count > self.MAX_FRAMES:
                raise ValueError(
                    f"Image has {frame_count} frames; at most "
                    f"{self.MAX_FRAMES} can be processed at once."
                )

            for frame_index in range(frame_count):
                source_image.seek(frame_index)
                frame = ImageOps.exif_transpose(source_image.copy())
                frame.thumbnail(
                    (self.MAX_DIMENSION, self.MAX_DIMENSION),
                    Image.Resampling.LANCZOS,
                )

                if frame.mode in {"RGBA", "LA"} or "transparency" in frame.info:
                    rgba = frame.convert("RGBA")
                    background = Image.new("RGB", rgba.size, "white")
                    background.paste(rgba, mask=rgba.getchannel("A"))
                    frame = background
                else:
                    frame = frame.convert("RGB")

                frame_sizes.append(frame.size)
                encoded_image = io.BytesIO()
                frame.save(encoded_image, format="JPEG", quality=85, optimize=True)
                image_data = encoded_image.getvalue()
                total_bytes += len(image_data)
                if total_bytes > self.MAX_REQUEST_IMAGE_BYTES:
                    raise ValueError(
                        "Converted image data exceeds the 20 MiB Azure request limit."
                    )

                encoded = base64.b64encode(image_data).decode("ascii")
                image_urls.append(f"data:image/jpeg;base64,{encoded}")

        message_content: list[dict[str, object]] = [
            {
                "type": "text",
                "text": (
                    "Describe this image for document search. Transcribe all "
                    "readable text accurately, and summarize the important "
                    "visual information. Distinguish visible facts from "
                    "uncertainty. For multiple frames, describe each in order."
                ),
            }
        ]
        message_content.extend(
            {
                "type": "image_url",
                "image_url": {"url": image_url, "detail": "high"},
            }
            for image_url in image_urls
        )

        response = get_vision_llm().invoke([HumanMessage(content=message_content)])
        description = response.content
        if not isinstance(description, str) or not description.strip():
            raise ValueError("Azure OpenAI returned an empty image description.")

        document_metadata: dict[str, object] = {
            **(metadata or {}),
            "file_name": path.name,
            "image_frame_count": len(frame_sizes),
            "image_width": frame_sizes[0][0],
            "image_height": frame_sizes[0][1],
            "source_type": "image",
        }

        return [
            Document(
                page_content=description.strip(),
                metadata=document_metadata,
            )
        ]

    def lazy_load(
        self,
        source: str | Path,
        *,
        metadata: dict[str, object] | None = None,
    ) -> Iterator[Document]:
        yield from self.load(source, metadata=metadata)

    @staticmethod
    def _validate_source(
        source: str | Path,
    ) -> Path:
        path = Path(source)

        if not path.exists():
            raise FileNotFoundError(f"Image file not found: {path}")

        if not path.is_file():
            raise ValueError(f"Image source is not a file: {path}")

        if path.suffix.lower() not in ImageLoader.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported image format: {path.suffix}")

        return path
