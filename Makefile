.PHONY: install test smoke report health lint

install:
	python3 -m pip install -r requirements.txt

test:
	python3 -m pytest -q

smoke:
	python3 -m pytest -q -m smoke

report:
	mkdir -p reports
	python3 -m pytest -q --junitxml=reports/junit.xml --html=reports/report.html --self-contained-html

health:
	bash scripts/health_check.sh --json

lint:
	python3 -m compileall -q src tests
	bash -n scripts/health_check.sh scripts/run_tests.sh
