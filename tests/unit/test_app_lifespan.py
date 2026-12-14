import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI

from main import lifespan


class AppLifespanTests(unittest.IsolatedAsyncioTestCase):
    async def test_lifespan_starts_and_stops_ingestion_worker(self) -> None:
        app = FastAPI()
        worker = SimpleNamespace(run_forever=AsyncMock())
        rag_container = SimpleNamespace(ingestion_worker=worker)

        with (
            patch("main.database.connect", new_callable=AsyncMock) as connect,
            patch("main.database.close", new_callable=AsyncMock) as close,
            patch("main.create_rag_container", return_value=rag_container),
        ):
            async with lifespan(app):
                await asyncio.sleep(0)
                worker.run_forever.assert_awaited_once()

        connect.assert_awaited_once()
        close.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
