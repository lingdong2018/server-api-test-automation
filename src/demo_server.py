"""Dependency-free demo API used by the test suite.

This is not a production service. It exists so reviewers can run the whole
automation project locally and in CI without external accounts or data.
"""

from __future__ import annotations

import argparse
import json
import re
import threading
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DEFAULT_TOKEN = "demo-token"


class DemoStore:
    """Thread-safe in-memory user store."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._next_id = 3
        self._users: dict[int, dict[str, Any]] = {
            1: {"id": 1, "name": "Ada Lovelace", "email": "ada@example.com"},
            2: {"id": 2, "name": "Alan Turing", "email": "alan@example.com"},
        }

    def list_users(self) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(user) for user in self._users.values()]

    def get_user(self, user_id: int) -> dict[str, Any] | None:
        with self._lock:
            user = self._users.get(user_id)
            return dict(user) if user else None

    def create_user(self, name: str, email: str) -> dict[str, Any] | None:
        with self._lock:
            if any(user["email"] == email for user in self._users.values()):
                return None
            user = {"id": self._next_id, "name": name, "email": email}
            self._users[self._next_id] = user
            self._next_id += 1
            return dict(user)

    def update_user(
        self, user_id: int, name: str | None, email: str | None
    ) -> dict[str, Any] | str | None:
        with self._lock:
            user = self._users.get(user_id)
            if user is None:
                return None
            if email is not None and any(
                item["email"] == email and item["id"] != user_id
                for item in self._users.values()
            ):
                return "duplicate"
            if name is not None:
                user["name"] = name
            if email is not None:
                user["email"] = email
            return dict(user)

    def delete_user(self, user_id: int) -> bool:
        with self._lock:
            return self._users.pop(user_id, None) is not None


def validate_user_payload(
    payload: Any, *, partial: bool = False
) -> tuple[str | None, str | None, str | None]:
    """Return (name, email, error)."""

    if not isinstance(payload, dict):
        return None, None, "JSON object is required"

    name = payload.get("name")
    email = payload.get("email")

    if not partial or "name" in payload:
        if not isinstance(name, str) or not name.strip():
            return None, None, "name is required"
        name = name.strip()
    else:
        name = None

    if not partial or "email" in payload:
        if not isinstance(email, str) or not EMAIL_PATTERN.match(email.strip()):
            return None, None, "valid email is required"
        email = email.strip().lower()
    else:
        email = None

    return name, email, None


def make_handler(store: DemoStore, token: str) -> type[BaseHTTPRequestHandler]:
    class DemoHandler(BaseHTTPRequestHandler):
        server_version = "DemoAPI/1.0"

        def log_message(self, format: str, *args: Any) -> None:
            # Keep test output readable; the API client logs each request.
            return

        def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_error(self, status: HTTPStatus, message: str) -> None:
            self._send_json(status, {"error": message})

        def _authorized(self) -> bool:
            return self.headers.get("Authorization") == f"Bearer {token}"

        def _require_auth(self) -> bool:
            if self._authorized():
                return True
            self._send_error(HTTPStatus.UNAUTHORIZED, "unauthorized")
            return False

        def _read_json(self) -> Any:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            if not raw:
                return {}
            return json.loads(raw.decode("utf-8"))

        @staticmethod
        def _user_id(path: str) -> int | None:
            match = re.fullmatch(r"/api/users/(\d+)", path)
            return int(match.group(1)) if match else None

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok",
                        "service": "demo-api",
                        "version": "1.0.0",
                        "timestamp": datetime.now(UTC).isoformat(),
                    },
                )
                return
            if path == "/api/users":
                users = store.list_users()
                self._send_json(
                    HTTPStatus.OK, {"items": users, "total": len(users)}
                )
                return

            user_id = self._user_id(path)
            if user_id is not None:
                user = store.get_user(user_id)
                if user is None:
                    self._send_error(HTTPStatus.NOT_FOUND, "user not found")
                else:
                    self._send_json(HTTPStatus.OK, user)
                return

            self._send_error(HTTPStatus.NOT_FOUND, "route not found")

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            if path != "/api/users":
                self._send_error(HTTPStatus.NOT_FOUND, "route not found")
                return
            if not self._require_auth():
                return
            try:
                payload = self._read_json()
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_error(HTTPStatus.BAD_REQUEST, "invalid JSON")
                return

            name, email, error = validate_user_payload(payload)
            if error:
                self._send_error(HTTPStatus.UNPROCESSABLE_ENTITY, error)
                return

            user = store.create_user(name or "", email or "")
            if user is None:
                self._send_error(HTTPStatus.CONFLICT, "email already exists")
                return
            self._send_json(HTTPStatus.CREATED, user)

        def do_PATCH(self) -> None:
            path = urlparse(self.path).path
            user_id = self._user_id(path)
            if user_id is None:
                self._send_error(HTTPStatus.NOT_FOUND, "route not found")
                return
            if not self._require_auth():
                return
            try:
                payload = self._read_json()
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_error(HTTPStatus.BAD_REQUEST, "invalid JSON")
                return

            name, email, error = validate_user_payload(payload, partial=True)
            if error:
                self._send_error(HTTPStatus.UNPROCESSABLE_ENTITY, error)
                return

            result = store.update_user(user_id, name, email)
            if result is None:
                self._send_error(HTTPStatus.NOT_FOUND, "user not found")
            elif result == "duplicate":
                self._send_error(HTTPStatus.CONFLICT, "email already exists")
            else:
                self._send_json(HTTPStatus.OK, result)

        def do_DELETE(self) -> None:
            path = urlparse(self.path).path
            user_id = self._user_id(path)
            if user_id is None:
                self._send_error(HTTPStatus.NOT_FOUND, "route not found")
                return
            if not self._require_auth():
                return
            if not store.delete_user(user_id):
                self._send_error(HTTPStatus.NOT_FOUND, "user not found")
                return
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Content-Length", "0")
            self.end_headers()

    return DemoHandler


def create_server(
    host: str = "127.0.0.1", port: int = 0, token: str = DEFAULT_TOKEN
) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(DemoStore(), token))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the demo API server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18080)
    parser.add_argument("--token", default=DEFAULT_TOKEN)
    args = parser.parse_args()

    server = create_server(args.host, args.port, args.token)
    print(f"Demo API listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
