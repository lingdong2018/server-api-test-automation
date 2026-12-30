from __future__ import annotations

import threading
from collections.abc import Iterator

import pytest

from api_client import ApiClient
from config import Settings, load_settings
from demo_server import create_server


@pytest.fixture(scope="session")
def settings() -> Settings:
    return load_settings()


@pytest.fixture(scope="session")
def base_url(settings: Settings) -> Iterator[str]:
    """Use BASE_URL when provided; otherwise run the bundled demo API."""

    if settings.base_url:
        yield settings.base_url
        return

    server = create_server(token=settings.api_token)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    try:
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


@pytest.fixture(scope="session")
def client(base_url: str, settings: Settings) -> Iterator[ApiClient]:
    api_client = ApiClient(
        base_url=base_url,
        token=settings.api_token,
        timeout=settings.request_timeout,
    )
    try:
        yield api_client
    finally:
        api_client.close()
