import pytest

from api_client import ApiClient
from assertions import (
    assert_field_equals,
    assert_has_keys,
    assert_json_object,
    assert_response_time,
    assert_status,
)
from config import Settings


@pytest.mark.smoke
@pytest.mark.api
def test_health_endpoint_reports_ok(client: ApiClient, settings: Settings) -> None:
    response = client.get("/health")

    assert_status(response, 200)
    payload = assert_json_object(response)
    assert_has_keys(payload, ["status", "service", "version", "timestamp"])
    assert_field_equals(payload, "status", "ok")
    assert_response_time(response, settings.health_response_budget_ms)


@pytest.mark.api
def test_unknown_route_returns_json_404(client: ApiClient) -> None:
    response = client.get("/api/does-not-exist")

    assert_status(response, 404)
    payload = assert_json_object(response)
    assert_field_equals(payload, "error", "route not found")
