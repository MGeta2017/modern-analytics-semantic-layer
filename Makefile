.PHONY: install build test export docs clean
install:
	pip install -r requirements.txt
build:
	DBT_PROFILES_DIR=. dbt build
test:
	DBT_PROFILES_DIR=. dbt test
export:
	python3 scripts/export_for_powerbi.py
docs:
	DBT_PROFILES_DIR=. dbt docs generate
clean:
	rm -rf target logs dev.duckdb powerbi/data
