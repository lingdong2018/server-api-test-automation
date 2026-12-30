"""Configuration loading for the test suite.

Priority: environment variables > config/settings.yaml > local defaults.
Real credentials must come from the environment or a CI secret store, never
from a committed file.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "settings.yaml"


@dataclass(frozen=True)
class Settings:
    base_url: str | None
    api_token: str
    request_timeout: float
    health_response_budget_ms: int

    @property
    def use_demo_server(self) -> bool:
        return not self.base_url


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}
    if not isinstance(data, dict):
        raise TypeError(f"Config file must contain a mapping: {path}")
    return data


def load_settings(config_path: Path = DEFAULT_CONFIG_PATH) -> Settings:
    """Load settings, allowing environment variables to override the file."""

    raw = _load_yaml(config_path)

    base_url = os.getenv("BASE_URL", str(raw.get("base_url") or "")).strip()
    api_token = os.getenv("API_TOKEN", str(raw.get("api_token") or "demo-token"))
    timeout = float(os.getenv("REQUEST_TIMEOUT", raw.get("request_timeout", 5)))
    budget = int(raw.get("health_response_budget_ms", 1000))

    if timeout <= 0:
        raise ValueError("REQUEST_TIMEOUT must be greater than zero")
    if budget <= 0:
        raise ValueError("health_response_budget_ms must be greater than zero")

    return Settings(
        base_url=base_url.rstrip("/") or None,
        api_token=api_token,
        request_timeout=timeout,
        health_response_budget_ms=budget,
    )
