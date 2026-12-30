# Test strategy

## Goal

Show a maintainable automation approach for a server-side API: fast feedback
in CI, readable failures, data-driven negative cases and host-level checks
that can run on Linux without a heavy agent.

## Scope

In scope:

- Service health and availability signals
- Core user API behaviour: list, create, read, update, delete
- Authentication failures on write operations
- Input validation and duplicate-data conflicts
- Malformed JSON and unknown routes/users
- Response-time budget for the health endpoint
- Linux disk, memory, load and HTTP probe checks

Out of scope for this public sample:

- Load and stress testing
- Browser/UI automation
- Database internals
- Production monitoring and alerting
- Company-specific business rules or data

## Risk-based choices

| Risk | Mitigation in this suite |
| --- | --- |
| A write is retried and creates duplicate data | Client retries only idempotent GET requests |
| Tests pass locally but fail in CI because an external service is down | Bundled demo server starts on an ephemeral port |
| Negative cases become hard to maintain in code | Invalid payloads live in YAML with case IDs |
| A failure message does not explain what happened | Assertion helpers include status, body and timing |
| Secrets leak into Git or logs | Token comes from environment; logs mask Authorization |
| Host checks need the full Python stack | Health check is plain Bash + curl + standard Linux tools |

## Test levels

- **Smoke**: health endpoint, user list, Shell JSON output. Suitable before a
  deeper regression run.
- **API regression**: CRUD, auth, validation, conflicts and error handling.
- **Framework unit tests**: configuration precedence, assertion messages and
  payload validation.
- **Server checks**: the Shell script is tested as a real subprocess, including
  its failure exit code.

## Reporting

CI always uploads `reports/junit.xml` and `reports/report.html`, including on
failure, so a reviewer can see which case failed without rerunning locally.

## Extending to a real environment

1. Set `BASE_URL` and `API_TOKEN` in the CI secret store.
2. Replace demo-only expectations (seed users, demo token) with environment
   fixtures or test-data setup/teardown.
3. Add contract/schema checks for critical responses.
4. Add performance budgets per endpoint, based on observed production-like
   latency rather than guessed numbers.
5. Publish trend data (pass rate, duration, flaky cases) instead of only the
   latest report.
