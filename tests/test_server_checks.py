from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
HEALTH_SCRIPT = PROJECT_ROOT / "scripts" / "health_check.sh"


def run_health_check(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(HEALTH_SCRIPT), *args],
        cwd=PROJECT_ROOT,
        text=True,
        capture_output=True,
        timeout=15,
        check=False,
    )


@pytest.mark.server
@pytest.mark.smoke
def test_health_check_script_returns_json(base_url: str) -> None:
    # Resource limits are relaxed here so this test verifies the HTTP/JSON
    # contract rather than the CI runner's current memory pressure.
    result = run_health_check(
        "--url",
        f"{base_url}/health",
        "--disk-limit",
        "101",
        "--memory-limit",
        "101",
        "--json",
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["status"] == "ok"
    assert payload["http_status"] == "ok"
    assert payload["http_code"] == 200
    assert payload["http_time_ms"] >= 0
    assert 0 <= payload["disk_usage_percent"] <= 100
    assert 0 <= payload["memory_usage_percent"] <= 100


@pytest.mark.server
def test_health_check_script_reports_http_failure() -> None:
    result = run_health_check(
        "--url", "http://127.0.0.1:9/health", "--timeout", "1", "--json"
    )

    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["status"] == "fail"
    assert payload["http_status"] == "fail"
