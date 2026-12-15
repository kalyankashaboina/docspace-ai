import httpx
from anthropic import (
    APIConnectionError as AnthropicAPIConnectionError,
)
from anthropic import (
    APIError as AnthropicAPIError,
)
from anthropic import (
    AuthenticationError as AnthropicAuthenticationError,
)
from anthropic import (
    NotFoundError as AnthropicNotFoundError,
)
from anthropic import (
    RateLimitError as AnthropicRateLimitError,
)
from fastapi import HTTPException, status
from langchain_core.language_models import BaseChatModel
from openai import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    NotFoundError,
    RateLimitError,
)

from app.providers.llm.factory import ProviderId
from app.rag.exceptions import RAGConfigurationError

PROVIDER_NAMES = {
    "openai": "OpenAI",
    "azure-openai": "Azure OpenAI",
    "grok": "Grok (xAI)",
    "groq": "Groq",
    "gemini": "Google Gemini",
    "anthropic": "Claude (Anthropic)",
}


async def verify_provider_connection(
    provider: ProviderId,
    model: BaseChatModel,
) -> None:
    provider_name = PROVIDER_NAMES.get(provider)
    if provider_name is None:
        raise RAGConfigurationError()
    try:
        await model.ainvoke("Reply with OK.")
    except (AuthenticationError, AnthropicAuthenticationError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"{provider_name} rejected the API key.",
        ) from error
    except (NotFoundError, AnthropicNotFoundError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"The selected model is not available from {provider_name}.",
        ) from error
    except (RateLimitError, AnthropicRateLimitError) as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"{provider_name} rate-limited the connection test.",
        ) from error
    except (
        APIConnectionError,
        AnthropicAPIConnectionError,
        httpx.HTTPError,
        TimeoutError,
    ) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Could not reach {provider_name}. Try again shortly.",
        ) from error
    except (APIError, AnthropicAPIError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{provider_name} rejected the connection test.",
        ) from error
