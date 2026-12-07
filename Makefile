.PHONY: install pipeline extract transform dbt-test dbt-docs dashboard test lint

PYTHON ?= python

install:
	$(PYTHON) -m pip install -e ".[dev]"

pipeline:
	$(PYTHON) -m src.pipeline --step all

extract:
	$(PYTHON) -m src.pipeline --step extract-load

transform:
	$(PYTHON) -m src.pipeline --step transform

dbt-test:
	dbt test --profiles-dir dbt_project --project-dir dbt_project

dbt-docs:
	dbt docs generate --profiles-dir dbt_project --project-dir dbt_project
	dbt docs serve --profiles-dir dbt_project --project-dir dbt_project

dashboard:
	streamlit run dashboard/app.py

test:
	pytest

lint:
	ruff check .
