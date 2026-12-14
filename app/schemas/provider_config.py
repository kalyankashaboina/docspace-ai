from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, SecretStr, field_validator


class ProviderConfigUpdate(BaseModel):
    provider: Literal["azure-openai"] = "azure-openai"
    deployment_name: str = Field(min_length=1, max_length=255)
    endpoint: str = Field(min_length=1, max_length=2048)
    api_version: str = Field(min_length=1, max_length=64)
    api_key: SecretStr | None = Field(default=None, max_length=4096)

    @field_validator("deployment_name", "api_version", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("endpoint")
    @classmethod
    def validate_azure_endpoint(cls, value: str) -> str:
        endpoint = value.strip()
        parsed = urlsplit(endpoint)
        hostname = (parsed.hostname or "").lower()
        allowed_domains = (
            "openai.azure.com",
            "openai.azure.us",
            "cognitiveservices.azure.com",
        )
        if (
            parsed.scheme != "https"
            or not hostname
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or parsed.port not in {None, 443}
            or parsed.username
            or parsed.password
            or not any(
                hostname == domain or hostname.endswith(f".{domain}")
                for domain in allowed_domains
            )
        ):
            raise ValueError("Enter a valid HTTPS Azure OpenAI resource endpoint.")
        return endpoint.rstrip("/")

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and not value.get_secret_value().strip():
            raise ValueError("API key cannot be blank.")
        return value


class ProviderConfigResponse(BaseModel):
    provider: Literal["azure-openai"]
    deployment_name: str
    endpoint: str
    api_version: str
    is_configured: Literal[True] = True
