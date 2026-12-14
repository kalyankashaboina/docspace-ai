import os
import unittest


@unittest.skipUnless(
    os.getenv("RUN_AZURE_OPENAI_INTEGRATION_TESTS") == "1",
    "Set RUN_AZURE_OPENAI_INTEGRATION_TESTS=1 to call the live Azure OpenAI provider.",
)
class AzureOpenAIProviderIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_provider_answers_a_simple_greeting(self) -> None:
        from app.config.settings import settings
        from app.rag.llm.providers.azure_openai import AzureOpenAILLMProvider

        provider = AzureOpenAILLMProvider(settings=settings)

        answer = await provider.generate(
            "Hi! Please reply with a short greeting.",
        )

        self.assertIsInstance(answer, str)
        self.assertTrue(
            answer.strip(),
            "Azure OpenAI returned an empty answer.",
        )
        print(f"Azure OpenAI response to greeting: {answer.strip()}")


if __name__ == "__main__":
    unittest.main()
