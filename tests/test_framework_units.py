import pytest

from api_client import ApiResponse
from assertions import assert_response_time, assert_status
from config import load_settings
from demo_server import validate_user_payload


@pytest.mark.unit
def test_environment_overrides_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BASE_URL", "https://test.example.com/")
    monkeypatch.setenv("API_TOKEN", "secret-from-env")
    monkeypatch.setenv("REQUEST_TIMEOUT", "9")

    settings = load_settings()

    assert settings.base_url == "https://test.example.com"
    assert settings.api_token == "secret-from-env"
    assert settings.request_timeout == 9
    assert settings.use_demo_server is False


@pytest.mark.unit
def test_assertion_failure_includes_response_body() -> None:
    response = ApiResponse(
        status_code=500,
        data={"error": "boom"},
        text='{"error": "boom"}',
        elapsed_ms=12,
        headers={},
    )

    with pytest.raises(AssertionError, match="boom"):
        assert_status(response, 200)


@pytest.mark.unit
def test_response_time_budget_is_enforced() -> None:
    response = ApiResponse(
        status_code=200, data={}, text="{}", elapsed_ms=1500, headers={}
    )

    with pytest.raises(AssertionError, match="over the 1000 ms budget"):
        assert_response_time(response, 1000)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("payload", "expected_error"),
    [
        ({"email": "a@example.com"}, "name is required"),
        ({"name": "A", "email": "bad"}, "valid email is required"),
        ("not-an-object", "JSON object is required"),
    ],
)
def test_payload_validation(payload: object, expected_error: str) -> None:
    _, _, error = validate_user_payload(payload)
    assert error == expected_error
