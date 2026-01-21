# MediQuality Analytics Platform - Setup Guide

## Prerequisites

- Docker Desktop installed and running
- At least 8GB RAM allocated to Docker
- 20GB free disk space
- (Optional) Groq API key for LLM features

## Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/mediquality-analytics.git
cd mediquality-analytics
```

### 2. Initial Setup
```bash
make setup
```

This will:
- Create `.env` file from template
- Create necessary directories
- Build Docker images

### 3. Configure Environment

Edit `.env` file:
```bash
# Required
AIRFLOW_UID=50000

# Optional - for LLM features
GROQ_API_KEY=your_groq_api_key_here
```

### 4. Start Services
```bash
make start
```

Wait 2-3 minutes for services to initialize.

### 5. Access Applications

- **Airflow UI**: http://localhost:8080
  - Username: `admin`
  - Password: `admin`

- **Streamlit Dashboard**: http://localhost:8501

### 6. Initialize Data Pipeline

First, initialize Great Expectations:
```bash
make init-ge
```

Then trigger the master pipeline:
```bash
make trigger-pipeline
```

Or manually trigger DAGs in Airflow UI:
1. `cms_data_ingestion`
2. `fda_data_ingestion`
3. `dbt_transformation`
4. `data_quality_validation`

## Development Workflow

### Run dbt Transformations
```bash
make dbt-run
```

### Run Data Quality Checks
```bash
make quality-check
```

### View dbt Documentation
```bash
make dbt-docs
```

Then open http://localhost:8080

### Run Tests
```bash
# All tests
make test

# Unit tests only
make test-unit

# Integration tests
make test-integration
```

### Code Formatting
```bash
# Check formatting
make lint

# Auto-format
make format
```

## Troubleshooting

### Services won't start
```bash
# Check logs
make logs

# Clean restart
make clean
make setup
make start
```

### Airflow shows errors
```bash
# Check Airflow logs
docker-compose logs airflow-webserver
docker-compose logs airflow-scheduler

# Reset Airflow database
make clean
make start
```

### dbt models fail
```bash
# Check dbt compilation
make dbt-test

# View detailed logs
docker-compose exec airflow-webserver dbt run --project-dir /opt/airflow/dbt_project --debug
```

### DuckDB connection issues
```bash
# Verify database exists
ls -lh lakehouse/mediquality.duckdb

# Open shell and test
make shell-airflow
duckdb /opt/airflow/lakehouse/mediquality.duckdb
```

## Production Deployment

### 1. Update Environment Variables

Set production values in `.env`:
```bash
AIRFLOW__CORE__EXECUTOR=CeleryExecutor
AIRFLOW__CELERY__BROKER_URL=redis://redis:6379/0
AIRFLOW__CELERY__RESULT_BACKEND=db+postgresql://airflow:airflow@postgres/airflow
```

### 2. Configure Email Alerts

In `airflow.cfg` or environment:
```bash
AIRFLOW__SMTP__SMTP_HOST=smtp.gmail.com
AIRFLOW__SMTP__SMTP_USER=your-email@gmail.com
AIRFLOW__SMTP__SMTP_PASSWORD=your-app-password
AIRFLOW__SMTP__SMTP_MAIL_FROM=your-email@gmail.com
```

### 3. Set Production Profiles

In `dbt_project/profiles.yml`, use `prod` target:
```yaml
mediquality:
  target: prod
  outputs:
    prod:
      type: duckdb
      path: /opt/airflow/lakehouse/mediquality_prod.duckdb
      threads: 8
```

### 4. Schedule DAGs

Update DAG schedules in production:

- `cms_data_ingestion`: `0 1 * * *` (1 AM daily)
- `fda_data_ingestion`: `0 1 * * *` (1 AM daily)
- `dbt_transformation`: `0 2 * * *` (2 AM daily)
- `data_quality_validation`: `0 4 * * *` (4 AM daily)

## Maintenance

### Backup Database
```bash
cp lakehouse/mediquality.duckdb backups/mediquality_$(date +%Y%m%d).duckdb
```

### Clean Old Logs
```bash
find lakehouse/ -name "*.log" -mtime +30 -delete
```

### Update Dependencies
```bash
# Update Docker images
docker-compose pull

# Rebuild
make clean
make setup
make start
```

## Support

For issues and questions:
- Check logs: `make logs`
- Review documentation in `/docs`
- Open GitHub issue with error details