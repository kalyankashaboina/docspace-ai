from enum import StrEnum


class SourceType(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    TEXT = "text"
    URL = "url"
    IMAGE = "image"
