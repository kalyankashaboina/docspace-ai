import unittest
from unittest.mock import patch

from app.rag import factory


class RAGFactoryTests(unittest.TestCase):
    def setUp(self) -> None:
        factory.get_rag_service.cache_clear()
        factory.get_vector_store.cache_clear()

    def tearDown(self) -> None:
        factory.get_rag_service.cache_clear()
        factory.get_vector_store.cache_clear()

    def test_rag_components_are_created_on_first_use_and_reused(self) -> None:
        embedder = object()
        vector_store = object()
        llm = object()
        rag_service = object()

        with (
            patch(
                "app.rag.embedder.Embedder",
                return_value=embedder,
            ) as create_embedder,
            patch(
                "app.rag.chroma.ChromaVectorStore",
                return_value=vector_store,
            ) as create_vector_store,
            patch(
                "app.rag.azure_openai.AzureOpenAI",
                return_value=llm,
            ) as create_llm,
            patch(
                "app.rag.service.RAGService",
                return_value=rag_service,
            ) as create_service,
        ):
            first = factory.get_rag_service()
            second = factory.get_rag_service()

        self.assertIs(first, rag_service)
        self.assertIs(second, rag_service)
        create_embedder.assert_called_once()
        create_vector_store.assert_called_once()
        create_llm.assert_called_once()
        create_service.assert_called_once_with(
            embedder=embedder,
            vector_store=vector_store,
            llm=llm,
        )
