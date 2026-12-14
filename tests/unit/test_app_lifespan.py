import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI

from main import lifespan


class AppLifespanTests(unittest.IsolatedAsyncioTestCase):
    async def test_lifespan_only_connects_and_closes_database(self) -> None:
        app = FastAPI()

        with (
            patch("main.database.connect", new_callable=AsyncMock) as connect,
            patch("main.database.close", new_callable=AsyncMock) as close,
        ):
            async with lifespan(app):
                connect.assert_awaited_once()
                close.assert_not_awaited()
                self.assertFalse(hasattr(app.state, "rag"))
                self.assertFalse(hasattr(app.state, "rag_service"))
                self.assertFalse(hasattr(app.state, "vector_store"))

        connect.assert_awaited_once()
        close.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
