# MediQuality Analytics Platform

A production-grade healthcare analytics platform combining CMS hospital quality metrics with FDA adverse drug event data, built with modern data engineering best practices.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Docker](https://img.shields.io/badge/docker-required-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## 🎯 Project Overview

This platform demonstrates:
- **Modern Data Stack**: Airflow, dbt, DuckDB, Great Expectations
- **Medallion Architecture**: Bronze (raw) → Silver (cleaned) → Gold (analytics)
- **Data Quality**: Automated validation with Great Expectations
- **AI Integration**: LLM-powered natural language SQL queries
- **Production Practices**: Testing, CI/CD, documentation

## 🏗️ Architecture
```
CMS API + FDA API → Airflow → Bronze → dbt → Silver → Gold → Streamlit + LLM
                      ↓                                         ↑
                 Parquet Files                             DuckDB
```

**Key Technologies**:
- **Orchestration**: Apache Airflow
- **Storage**: DuckDB + Parquet (lakehouse pattern)
- **Transformation**: dbt-core with DuckDB adapter
- **Data Quality**: Great Expectations
- **Frontend**: Streamlit
- **LLM**: Groq API (Mixtral-8x7B)
- **Infrastructure**: Docker Compose

## 📊 Data Sources

### CMS Hospital Compare
- Hospital General Information
- Healthcare Associated Infections (HAI)
- Readmissions and Deaths
- Timely and Effective Care

### OpenFDA
- Adverse Drug Event Reports (FAERS)
- Drug labels and indications

## 🚀 Quick Start

### Prerequisites
- Docker Desktop (8GB+ RAM)
- 20GB free disk space
- (Optional) Groq API key

### Setup
```bash
# Clone repository
git clone https://github.com/yourusername/mediquality-analytics.git
cd mediquality-analytics

# Initial setup
make setup

# Configure (edit .env with your Groq API key if using LLM features)
nano .env

# Start all services
make start
```

### Access Applications

- **Airflow UI**: http://localhost:8080 (admin/admin)
- **Streamlit Dashboard**: http://localhost:8501

### Run Pipeline
```bash
# Initialize Great Expectations
make init-ge

# Trigger pipeline
make trigger-pipeline
```

Or manually in Airflow UI:
1. Enable and trigger `master_mediquality_pipeline` DAG

## 📁 Project Structure
```
mediquality-analytics/
├── airflow/              # Orchestration
│   ├── dags/            # Pipeline DAGs
│   └── plugins/         # Custom operators
├── dbt_project/         # Transformations
│   ├── models/
│   │   ├── bronze/      # Raw data views
│   │   ├── silver/      # Cleaned tables
│   │   └── gold/        # Analytics models
│   └── tests/           # Data tests
├── great_expectations/  # Data quality
│   └── expectations/    # Validation suites
├── app/                 # Streamlit dashboard
│   ├── streamlit_app.py
│   └── utils/           # LLM integration
├── tests/               # Unit & integration tests
├── docs/                # Documentation
└── docker-compose.yml   # Services config
```

## 🧪 Development

### Run Tests
```bash
# All tests
make test

# Unit tests only
make test-unit

# Integration tests
make test-integration
```

### Code Quality
```bash
# Lint code
make lint

# Auto-format
make format
```

### dbt Development
```bash
# Run transformations
make dbt-run

# Run tests
make dbt-test

# View documentation
make dbt-docs
```

### Data Quality
```bash
# Run validations
make quality-check
```

## 📈 Features

### Hospital Quality Analytics
- Infection rate tracking (CLABSI, CAUTI, SSI)
- Hospital safety scorecards
- State-level comparisons
- Trend analysis

### Drug Safety Monitoring
- Adverse event aggregation
- Severity classification
- Risk profiling
- Patient demographic analysis

### Natural Language Queries
```
User: "Which hospitals in Arizona have the best safety ratings?"
AI: [Generates and executes SQL query, displays results]
```

### Data Quality Dashboard
- Validation results tracking
- Table statistics
- Success rate monitoring

## 🔧 Configuration

### Environment Variables
```bash
# Airflow
AIRFLOW_UID=50000
AIRFLOW__CORE__EXECUTOR=LocalExecutor

# LLM (Optional)
GROQ_API_KEY=your_groq_api_key

# Database
DUCKDB_PATH=/opt/airflow/lakehouse/mediquality.duckdb
```

### Pipeline Scheduling

Default schedules (customizable in DAGs):
- Data Ingestion: 1 AM daily
- Transformations: 2 AM daily
- Quality Checks: 4 AM daily

## 📚 Documentation

- [Setup Guide](docs/setup_guide.md)
- [Architecture](docs/architecture.md)
- [Data Dictionary](docs/data_dictionary.md)
- [API Documentation](docs/api_documentation.md)

## 🧹 Maintenance
```bash
# View logs
make logs

# Restart services
make restart

# Clean everything
make clean
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📝 License

This project is licensed under the MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

- CMS for public hospital quality data
- FDA for OpenFDA API access
- Anthropic for Groq API integration

## 📧 Contact

Your Name - [@yourtwitter](https://twitter.com/yourtwitter)

Project Link: [https://github.com/yourusername/mediquality-analytics](https://github.com/yourusername/mediquality-analytics)