#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
mkdir -p reports

python3 -m pytest -q \
  --junitxml=reports/junit.xml \
  --html=reports/report.html \
  --self-contained-html \
  "$@"
