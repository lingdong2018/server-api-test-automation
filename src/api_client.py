"""Small reusable HTTP client for API tests.

Design notes:
- One ``requests.Session`` is reused for connection pooling.
- Only idempotent GET requests are retried. Retrying writes automatically can
  hide defects and create duplicate data.
- Authorization values are masked in logs.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ApiResponse:
    status_code: int
    data: Any
    text: str
    elapsed_ms: float
    headers: dict[str, str]


class ApiClient:
    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        timeout: float = 5.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

        retry = Retry(
            total=2,
            backoff_factor=0.2,
            status_forcelist=(502, 503, 504),
            allowed_methods=frozenset({"GET"}),
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        self.session.headers.update(
            {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "server-api-test-automation/1.0",
            }
        )
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"

    def close(self) -> None:
        self.session.close()

    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        raw_body: str | None = None,
        headers: dict[str, str] | None = None,
        use_auth: bool = True,
    ) -> ApiResponse:
        url = f"{self.base_url}/{path.lstrip('/')}"
        request_headers = dict(headers or {})
        if not use_auth:
            # requests merges session headers; an empty value is not enough, so
            # send this one request through a prepared request without auth.
            prepared = requests.Request(
                method=method.upper(),
                url=url,
                json=json_body,
                data=raw_body,
                headers={
                    key: value
                    for key, value in self.session.headers.items()
                    if key.lower() != "authorization"
                }
                | request_headers,
            ).prepare()
            started = time.perf_counter()
            raw_response = self.session.send(prepared, timeout=self.timeout)
        else:
            started = time.perf_counter()
            raw_response = self.session.request(
                method=method.upper(),
                url=url,
                json=json_body,
                data=raw_body,
                headers=request_headers,
                timeout=self.timeout,
            )
        elapsed_ms = (time.perf_counter() - started) * 1000

        try:
            data: Any = raw_response.json() if raw_response.content else None
        except ValueError:
            data = None

        logger.info(
            "%s %s -> %s in %.1f ms (Authorization: %s)",
            method.upper(),
            path,
            raw_response.status_code,
            elapsed_ms,
            "Bearer ***" if use_auth and "Authorization" in self.session.headers else "none",
        )
        return ApiResponse(
            status_code=raw_response.status_code,
            data=data,
            text=raw_response.text,
            elapsed_ms=elapsed_ms,
            headers=dict(raw_response.headers),
        )

    def get(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("POST", path, **kwargs)

    def patch(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("PATCH", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("DELETE", path, **kwargs)
