# Sample test report

Latest local verification before publishing this repository:

```text
.....................                                                    [100%]
21 passed in 0.66s
```

Environment:

- Python 3.12
- Pytest with the bundled demo API server
- JUnit XML and self-contained HTML reports generated under `reports/`

Covered in the run:

- Health endpoint and unknown-route handling
- User list and full CRUD flow
- Data-driven validation cases from YAML
- Duplicate-email conflict
- Missing/wrong authorization token
- Malformed JSON
- Framework configuration and assertion helpers
- Shell health-check JSON output and HTTP-failure exit code

Generated HTML/XML reports are intentionally not committed. GitHub Actions
uploads fresh reports as artifacts for every CI run.
