from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from unittest.mock import AsyncMock

import pytest
from starlette.responses import Response

import main
import worker


def test_api_health_returns_503_when_database_is_unhealthy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        main.database,
        "db_health",
        AsyncMock(return_value=False),
    )
    response = Response()

    payload = asyncio.run(main.health_api(response))

    assert response.status_code == 503
    assert payload["status"] == "error"
    assert payload["version"] == main.settings.app_version


def test_api_health_returns_503_when_vector_store_is_unhealthy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        main.database,
        "db_health",
        AsyncMock(return_value=True),
    )
    monkeypatch.setattr(
        main.vector_database,
        "health_check",
        AsyncMock(side_effect=ConnectionError),
    )
    response = Response()

    payload = asyncio.run(main.health_api(response))

    assert response.status_code == 503
    assert payload["status"] == "error"
    assert payload["version"] == main.settings.app_version


def test_api_health_reports_current_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        main.database,
        "db_health",
        AsyncMock(return_value=True),
    )
    monkeypatch.setattr(
        main.vector_database,
        "health_check",
        AsyncMock(return_value=None),
    )
    response = Response()

    payload = asyncio.run(main.health_api(response))

    assert response.status_code == 200
    assert payload["status"] == "ok"
    assert payload["version"] == main.settings.app_version


def test_worker_health_endpoint_tracks_readiness(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PORT", "0")
    worker.worker_ready.clear()
    server = worker.start_worker_health_server()
    assert server is not None
    root_url = f"http://127.0.0.1:{server.server_address[1]}/"
    health_url = f"http://127.0.0.1:{server.server_address[1]}/health"

    try:
        with urllib.request.urlopen(root_url, timeout=3) as response:
            root_payload = json.loads(response.read())

        assert response.status == 200
        assert root_payload["message"] == "Worker service is running."
        assert root_payload["status"] == "starting"

        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(health_url, timeout=3)
        assert error.value.code == 503

        worker.worker_ready.set()
        with urllib.request.urlopen(health_url, timeout=3) as response:
            payload = json.loads(response.read())

        assert response.status == 200
        assert payload["status"] == "ready"
        assert payload["service"] == "worker"
        assert payload["version"] == worker.settings.app_version
    finally:
        worker.worker_ready.clear()
        server.shutdown()
        server.server_close()
