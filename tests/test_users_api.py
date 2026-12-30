from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import pytest
import yaml

from api_client import ApiClient
from assertions import (
    assert_field_equals,
    assert_has_keys,
    assert_json_object,
    assert_status,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CASES = yaml.safe_load(
    (PROJECT_ROOT / "data" / "test_cases.yaml").read_text(encoding="utf-8")
)["invalid_user_payloads"]


def unique_email(prefix: str = "tester") -> str:
    return f"{prefix}.{uuid.uuid4().hex[:10]}@example.com"


@pytest.mark.smoke
@pytest.mark.api
def test_list_users_returns_items_and_total(client: ApiClient) -> None:
    response = client.get("/api/users")

    assert_status(response, 200)
    payload = assert_json_object(response)
    assert_has_keys(payload, ["items", "total"])
    assert isinstance(payload["items"], list)
    assert payload["total"] == len(payload["items"])
    assert payload["total"] >= 2


@pytest.mark.api
def test_user_crud_flow(client: ApiClient) -> None:
    email = unique_email("crud")

    created = client.post(
        "/api/users", json_body={"name": "Grace Hopper", "email": email}
    )
    assert_status(created, 201)
    user = assert_json_object(created)
    assert_has_keys(user, ["id", "name", "email"])
    assert_field_equals(user, "email", email)

    fetched = client.get(f"/api/users/{user['id']}")
    assert_status(fetched, 200)
    assert_field_equals(assert_json_object(fetched), "name", "Grace Hopper")

    updated = client.patch(
        f"/api/users/{user['id']}", json_body={"name": "Grace M. Hopper"}
    )
    assert_status(updated, 200)
    assert_field_equals(assert_json_object(updated), "name", "Grace M. Hopper")

    deleted = client.delete(f"/api/users/{user['id']}")
    assert_status(deleted, 204)

    missing = client.get(f"/api/users/{user['id']}")
    assert_status(missing, 404)


@pytest.mark.api
@pytest.mark.parametrize(
    "case", CASES, ids=[case["case_id"] for case in CASES]
)
def test_create_user_validation_is_data_driven(
    client: ApiClient, case: dict[str, Any]
) -> None:
    response = client.post("/api/users", json_body=case["payload"])

    assert_status(response, case["expected_status"])
    payload = assert_json_object(response)
    assert_field_equals(payload, "error", case["expected_error"])


@pytest.mark.api
def test_duplicate_email_is_rejected(client: ApiClient) -> None:
    email = unique_email("duplicate")
    first = client.post(
        "/api/users", json_body={"name": "First User", "email": email}
    )
    assert_status(first, 201)

    second = client.post(
        "/api/users", json_body={"name": "Second User", "email": email}
    )
    assert_status(second, 409)
    assert_field_equals(assert_json_object(second), "error", "email already exists")


@pytest.mark.api
def test_write_without_token_is_unauthorized(client: ApiClient) -> None:
    response = client.post(
        "/api/users",
        json_body={"name": "No Token", "email": unique_email("notoken")},
        use_auth=False,
    )

    assert_status(response, 401)
    assert_field_equals(assert_json_object(response), "error", "unauthorized")


@pytest.mark.api
def test_write_with_wrong_token_is_unauthorized(client: ApiClient) -> None:
    response = client.post(
        "/api/users",
        json_body={"name": "Wrong Token", "email": unique_email("wrong")},
        headers={"Authorization": "Bearer wrong-token"},
    )

    assert_status(response, 401)


@pytest.mark.api
def test_malformed_json_returns_400(client: ApiClient) -> None:
    response = client.post("/api/users", raw_body="{not-json")

    assert_status(response, 400)
    assert_field_equals(assert_json_object(response), "error", "invalid JSON")


@pytest.mark.api
def test_unknown_user_returns_404(client: ApiClient) -> None:
    response = client.get("/api/users/999999")

    assert_status(response, 404)
    assert_field_equals(assert_json_object(response), "error", "user not found")
