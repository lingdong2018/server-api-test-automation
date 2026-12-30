"""Readable assertion helpers with failure context."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from api_client import ApiResponse


def assert_status(response: ApiResponse, expected: int) -> None:
    assert response.status_code == expected, (
        f"Expected HTTP {expected}, got {response.status_code}. "
        f"Response body: {response.text!r}"
    )


def assert_json_object(response: ApiResponse) -> dict[str, Any]:
    assert isinstance(response.data, dict), (
        f"Expected a JSON object, got {type(response.data).__name__}: "
        f"{response.text!r}"
    )
    return response.data


def assert_has_keys(payload: dict[str, Any], keys: Iterable[str]) -> None:
    missing = [key for key in keys if key not in payload]
    assert not missing, f"Missing keys {missing} in payload: {payload!r}"


def assert_field_equals(payload: dict[str, Any], field: str, expected: Any) -> None:
    actual = payload.get(field)
    assert actual == expected, (
        f"Field {field!r}: expected {expected!r}, got {actual!r}. "
        f"Payload: {payload!r}"
    )


def assert_response_time(response: ApiResponse, budget_ms: float) -> None:
    assert response.elapsed_ms <= budget_ms, (
        f"Response took {response.elapsed_ms:.1f} ms, "
        f"over the {budget_ms:.0f} ms budget"
    )
