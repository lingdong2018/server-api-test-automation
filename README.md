# Server API Test Automation

[![CI](https://github.com/lingdong2018/server-api-test-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/lingdong2018/server-api-test-automation/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Pytest](https://img.shields.io/badge/Pytest-API%20%26%20Server%20Testing-green)

A public portfolio project that demonstrates practical test automation for
server-side systems: Python + Pytest for API testing, Shell for Linux health
checks, data-driven test cases, reusable assertions, HTML/JUnit reports and
GitHub Actions CI.

中文说明见 [README.zh-CN.md](README.zh-CN.md)。

## Why this project exists

I have worked in software testing for eight years, mainly around server
testing, Linux/Python/Shell automation and AI-assisted test development. This
repository is a clean, runnable sample of how I structure an automation suite
when the system under test is a backend service. It contains no company code,
credentials or production data.

The project ships with a small demo API server, so the full suite runs locally
and in CI without depending on an external service. Point `BASE_URL` to a real
test environment and the same client, assertions and reporting flow can be
reused.

## Highlights

- **API testing with Pytest** — health checks, CRUD flow, authentication,
  validation errors, duplicate-data handling and response-time assertions.
- **Data-driven cases** — invalid payloads and expected status codes live in
  `data/test_cases.yaml`, separate from test logic.
- **Reusable API client** — session reuse, timeouts, safe retries for
  idempotent `GET` requests, structured logging and masked authorization
  headers.
- **Linux/Shell checks** — `scripts/health_check.sh` checks HTTP status,
  response time, disk usage, memory usage and load average, and can emit JSON
  for automation pipelines.
- **Reports** — JUnit XML for CI and an optional HTML report for humans.
- **CI ready** — GitHub Actions runs the suite on Python 3.11 and 3.12 and
  uploads test reports as build artifacts.
- **No external dependency by default** — tests start the bundled demo server
  on an ephemeral port when `BASE_URL` is not configured.

## Quick start

```bash
git clone https://github.com/lingdong2018/server-api-test-automation.git
cd server-api-test-automation
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

Generate reports:

```bash
pytest -q \
  --junitxml=reports/junit.xml \
  --html=reports/report.html \
  --self-contained-html
```

Run the Shell health check against the demo server:

```bash
python3 src/demo_server.py --port 18080 &
bash scripts/health_check.sh --url http://127.0.0.1:18080/health --json
```

Test a real environment instead of the demo server:

```bash
BASE_URL=https://test.example.com API_TOKEN=your-token pytest -q
```

## Test coverage in this sample

| Area | Examples |
| --- | --- |
| Service health | `/health` status, version field, response-time budget |
| User API | list, create, read, update, delete |
| Authentication | missing token, wrong token, authorized write operations |
| Validation | missing fields, invalid email, duplicate email |
| Error handling | unknown user, malformed JSON, unsupported route |
| Server checks | HTTP probe, disk, memory, load average, JSON output |
| Framework quality | config loading, assertion helpers, retry policy |

## Architecture

```mermaid
flowchart LR
    A[Pytest test cases] --> B[API client]
    B --> C{BASE_URL set?}
    C -->|Yes| D[Real test environment]
    C -->|No| E[Bundled demo API server]
    A --> F[Shell health check]
    F --> G[Linux host metrics]
    A --> H[JUnit XML / HTML report]
    H --> I[GitHub Actions artifacts]
```

## Project structure

```text
.
├── .github/workflows/ci.yml      # GitHub Actions pipeline
├── config/settings.yaml          # Default test configuration
├── data/test_cases.yaml          # Data-driven API cases
├── docs/
│   ├── sample-report.md          # Example run summary
│   └── test-strategy.md          # Scope, risks and design decisions
├── scripts/
│   ├── health_check.sh           # Linux + HTTP health check
│   └── run_tests.sh              # Local/CI test entry point
├── src/
│   ├── api_client.py             # Reusable HTTP client
│   ├── assertions.py             # Readable assertion helpers
│   ├── config.py                 # Environment/YAML configuration
│   └── demo_server.py            # Dependency-free demo API
└── tests/
    ├── conftest.py               # Server/client fixtures
    ├── test_framework_units.py   # Framework unit tests
    ├── test_health.py            # Health endpoint tests
    ├── test_server_checks.py     # Shell script tests
    └── test_users_api.py         # User API tests
```

## Configuration

Configuration is loaded in this order:

1. Environment variables: `BASE_URL`, `API_TOKEN`, `REQUEST_TIMEOUT`
2. `config/settings.yaml`
3. Safe local defaults for the bundled demo server

See `.env.example` for the supported variables. Never commit real tokens.

## Design decisions

- **Pytest fixtures over global state** — each test run gets a clean demo
  server and client; tests stay independent and repeatable.
- **Retries only where safe** — the client retries idempotent `GET` requests,
  not writes, to avoid hiding real defects or creating duplicate data.
- **Assertions that explain failures** — helpers include status code, response
  body and timing context instead of a bare `assert False`.
- **Shell where Shell fits** — host-level checks stay in Bash so they can run
  on a Linux server without installing the Python test stack.
- **Demo server included** — reviewers can clone and run everything in one
  minute; the framework is still environment-agnostic.

More detail: [docs/test-strategy.md](docs/test-strategy.md).

## License

MIT
