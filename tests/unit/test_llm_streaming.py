import unittest
from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock, patch

from langchain_openai import AzureChatOpenAI

from app.config.settings import Settings
from app.rag.llm.providers.azure_openai import AzureOpenAILLMProvider


class FakeAzureClient:
    def __init__(self) -> None:
        self.prompts: list[str] = []
        self.requested_chunks = 0

    async def astream(
        self,
        prompt: str,
    ) -> AsyncIterator[SimpleNamespace]:
        self.prompts.append(prompt)
        for content in ("Hello", " there."):
            self.requested_chunks += 1
            yield SimpleNamespace(content=content)


class LLMStreamingTests(unittest.IsolatedAsyncioTestCase):
    def test_azure_provider_leaves_temperature_at_model_default(self) -> None:
        settings = SimpleNamespace(
            azure_openai_endpoint="https://example.openai.azure.com/",
            azure_openai_api_key="test-key",
            azure_openai_deployment="test-deployment",
            azure_openai_api_version="2025-04-01-preview",
        )

        with patch(
            "app.rag.llm.providers.azure_openai.AzureChatOpenAI",
        ) as client_factory:
            AzureOpenAILLMProvider(settings=cast(Settings, settings))

        self.assertNotIn(
            "temperature",
            client_factory.call_args.kwargs,
        )

    async def test_azure_provider_yields_chunks_from_live_stream(self) -> None:
        fake_client = FakeAzureClient()
        provider = AzureOpenAILLMProvider.__new__(AzureOpenAILLMProvider)
        provider._client = cast(AzureChatOpenAI, fake_client)

        tokens = provider.stream("test prompt")

        self.assertEqual(fake_client.requested_chunks, 0)
        self.assertEqual(await anext(tokens), "Hello")
        self.assertEqual(fake_client.requested_chunks, 1)
        self.assertEqual(await anext(tokens), " there.")
        self.assertEqual(fake_client.requested_chunks, 2)
        with self.assertRaises(StopAsyncIteration):
            await anext(tokens)

        self.assertEqual(fake_client.prompts, ["test prompt"])

    async def test_azure_provider_rejects_empty_prompt(self) -> None:
        provider = AzureOpenAILLMProvider.__new__(AzureOpenAILLMProvider)
        provider._client = Mock()

        with self.assertRaisesRegex(ValueError, "prompt is required"):
            async for _ in provider.stream("   "):
                self.fail("Empty prompts must not produce tokens.")


if __name__ == "__main__":
    unittest.main()
