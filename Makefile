.PHONY: help setup start stop clean test lint format docs

help:
	@echo "MediQuality Analytics Platform - Available Commands:"
	@echo ""
	@echo "  setup          - Initial project setup"
	@echo "  start          - Start all services"
	@echo "  stop           - Stop all services"
	@echo "  restart        - Restart all services"
	@echo "  clean          - Clean up containers and volumes"
	@echo "  test           - Run all tests"
	@echo "  test-unit      - Run unit tests only"
	@echo "  test-integration - Run integration tests"
	@echo "  lint           - Run code linters"
	@echo "  format         - Auto-format code"
	@echo "  dbt-run        - Run dbt transformations"
	@echo "  dbt-test       - Run dbt tests"
	@echo "  dbt-docs       - Generate and serve dbt documentation"
	@echo "  quality-check  - Run data quality validations"
	@echo "  logs           - Show logs from all services"
	@echo "  shell-airflow  - Open shell in Airflow container"
	@echo "  shell-app      - Open shell in Streamlit app container"

setup:
	@echo "Setting up MediQuality Analytics Platform..."
	cp .env.example .env
	mkdir -p lakehouse/bronze lakehouse/silver lakehouse/gold
	mkdir -p data_quality_reports
	docker-compose build
	@echo "Setup complete! Edit .env file with your configuration."

start:
	@echo "Starting services..."
	docker-compose up -d
	@echo "Services started!"
	@echo "Airflow UI: http://localhost:8080 (admin/admin)"
	@echo "Streamlit App: http://localhost:8501"

stop:
	@echo "Stopping services..."
	docker-compose down

restart: stop start

clean:
	@echo "Cleaning up..."
	docker-compose down -v
	rm -rf lakehouse/*
	rm -rf dbt_project/target
	rm -rf dbt_project/dbt_packages
	@echo "Cleanup complete!"

test:
	@echo "Running all tests..."
	docker-compose run --rm airflow-webserver pytest tests/ -v

test-unit:
	@echo "Running unit tests..."
	docker-compose run --rm airflow-webserver pytest tests/unit/ -v

test-integration:
	@echo "Running integration tests..."
	docker-compose run --rm airflow-webserver pytest tests/integration/ -v

lint:
	@echo "Running linters..."
	docker-compose run --rm airflow-webserver flake8 /opt/airflow/dags /opt/airflow/plugins
	docker-compose run --rm airflow-webserver black --check /opt/airflow/dags /opt/airflow/plugins
	docker-compose run --rm airflow-webserver isort --check-only /opt/airflow/dags /opt/airflow/plugins

format:
	@echo "Auto-formatting code..."
	docker-compose run --rm airflow-webserver black /opt/airflow/dags /opt/airflow/plugins
	docker-compose run --rm airflow-webserver isort /opt/airflow/dags /opt/airflow/plugins
	@echo "Formatting complete!"

dbt-run:
	@echo "Running dbt transformations..."
	docker-compose run --rm airflow-webserver dbt run --project-dir /opt/airflow/dbt_project

dbt-test:
	@echo "Running dbt tests..."
	docker-compose run --rm airflow-webserver dbt test --project-dir /opt/airflow/dbt_project

dbt-docs:
	@echo "Generating dbt documentation..."
	docker-compose run --rm airflow-webserver dbt docs generate --project-dir /opt/airflow/dbt_project
	docker-compose run --rm -p 8080:8080 airflow-webserver dbt docs serve --project-dir /opt/airflow/dbt_project

quality-check:
	@echo "Running data quality checks..."
	docker-compose run --rm airflow-webserver python /opt/airflow/scripts/run_data_quality_checks.py

logs:
	docker-compose logs -f

shell-airflow:
	docker-compose exec airflow-webserver /bin/bash

shell-app:
	docker-compose exec streamlit /bin/bash

init-ge:
	@echo "Initializing Great Expectations..."
	docker-compose run --rm airflow-webserver python /opt/airflow/scripts/initialize_lakehouse.py

trigger-pipeline:
	@echo "Triggering master pipeline..."
	docker-compose exec airflow-webserver airflow dags trigger master_mediquality_pipeline