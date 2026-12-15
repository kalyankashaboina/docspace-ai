from __future__ import annotations

from typing import Literal
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    Field,
    SecretStr,
    ValidationInfo,
    field_validator,
    model_validator,
)


class ProviderConfigUpdate(BaseModel):
    provider: Literal[
        "openai",
        "azure-openai",
        "grok",
        "groq",
        "gemini",
        "anthropic",
    ] = "azure-openai"
    deployment_name: str = Field(min_length=1, max_length=255)
    endpoint: str = Field(min_length=1, max_length=2048)
    api_version: str = Field(default="", max_length=64)
    api_key: SecretStr | None = Field(default=None, max_length=4096)

    @field_validator("deployment_name", "api_version", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("endpoint")
    @classmethod
    def validate_endpoint(cls, value: str, info: ValidationInfo) -> str:
        endpoint = value.strip()
        parsed = urlsplit(endpoint)
        hostname = (parsed.hostname or "").lower()

        provider = info.data.get("provider")
        allowed_compatible_endpoints = {
            "openai": ("api.openai.com", "/v1"),
            "grok": ("api.x.ai", "/v1"),
            "groq": ("api.groq.com", "/openai/v1"),
            "gemini": (
                "generativelanguage.googleapis.com",
                "/v1beta/openai",
            ),
            "anthropic": ("api.anthropic.com", "/v1"),
        }
        if provider in allowed_compatible_endpoints:
            allowed_host, allowed_path = allowed_compatible_endpoints[provider]
            if (
                parsed.scheme != "https"
                or hostname != allowed_host
                or parsed.path not in {allowed_path, f"{allowed_path}/"}
                or parsed.query
                or parsed.fragment
                or parsed.port not in {None, 443}
                or parsed.username
                or parsed.password
            ):
                raise ValueError(f"Enter a valid HTTPS {provider} API endpoint.")
            return endpoint.rstrip("/")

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

    @model_validator(mode="after")
    def validate_api_version_for_provider(self) -> ProviderConfigUpdate:
        if self.provider == "azure-openai" and not self.api_version:
            raise ValueError("An API version is required for Azure OpenAI.")
        return self

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and not value.get_secret_value().strip():
            raise ValueError("API key cannot be blank.")
        return value


class ProviderConfigResponse(BaseModel):
    provider: Literal[
        "openai",
        "azure-openai",
        "grok",
        "groq",
        "gemini",
        "anthropic",
    ]
    deployment_name: str
    endpoint: str
    api_version: str
    is_configured: Literal[True] = True
