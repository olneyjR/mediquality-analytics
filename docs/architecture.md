# MediQuality Analytics - Architecture Documentation

## System Overview

MediQuality Analytics is a modern data platform combining healthcare quality metrics from CMS with adverse drug event data from FDA, built using the medallion architecture pattern.

## Architecture Diagram
```
┌─────────────────────────────────────────────────────────────────┐
│                          Data Sources                            │
├──────────────────────────┬──────────────────────────────────────┤
│   CMS Hospital Quality   │    OpenFDA Adverse Events            │
│   - Hospital Info        │    - Drug Events                     │
│   - HAI Metrics          │    - Severity Data                   │
│   - Readmissions         │    - Patient Demographics            │
└──────────┬───────────────┴────────────────┬─────────────────────┘
           │                                │
           ▼                                ▼
┌──────────────────────────────────────────────────────────────────┐
│                    Ingestion Layer (Airflow)                     │
├──────────────────────────────────────────────────────────────────┤
│  - CMS Extractor          - FDA Extractor                        │
│  - Rate Limiting          - JSON Flattening                      │
│  - Incremental Loading    - Error Handling                       │
└──────────┬───────────────────────────────────┬──────────────────┘
           │                                   │
           ▼                                   ▼
┌──────────────────────────────────────────────────────────────────┐
│                    Bronze Layer (Raw Parquet)                    │
├──────────────────────────────────────────────────────────────────┤
│  /lakehouse/bronze/cms_hospitals/dt=YYYY-MM-DD/data.parquet     │
│  /lakehouse/bronze/cms_infections/dt=YYYY-MM-DD/data.parquet    │
│  /lakehouse/bronze/fda_adverse_events/dt=YYYY-MM-DD/            │
│                                                                   │
│  Characteristics:                                                │
│  - Schema validation only                                        │
│  - Partitioned by ingestion date                                 │
│  - Preserves source data exactly                                 │
└──────────┬──────────────────────────────────────────────────────┘
           │
           ▼ dbt run --select bronze
┌──────────────────────────────────────────────────────────────────┐
│                  Silver Layer (Cleaned Tables)                   │
├──────────────────────────────────────────────────────────────────┤
│  stg_cms_hospitals      - Standardized hospital data             │
│  stg_cms_infections     - Cleaned infection metrics              │
│  stg_fda_events         - Flattened adverse events               │
│                                                                   │
│  Transformations:                                                │
│  - Type casting                                                  │
│  - Deduplication                                                 │
│  - Standardization                                               │
│  - Business key validation                                       │
└──────────┬──────────────────────────────────────────────────────┘
           │
           ▼ dbt run --select gold
┌──────────────────────────────────────────────────────────────────┐
│                 Gold Layer (Analytics-Ready)                     │
├──────────────────────────────────────────────────────────────────┤
│  Dimensions (SCD Type 2):        Facts (Incremental):            │
│  - dim_hospital                  - fact_hospital_quality         │
│  - dim_drug                      - fact_adverse_events           │
│  - dim_date                                                      │
│                                                                   │
│  Marts (Pre-aggregated):                                         │
│  - mart_hospital_safety_scorecard                                │
│  - mart_drug_risk_profile                                        │
│                                                                   │
│  Star Schema for analytics and BI tools                          │
└──────────┬──────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────┐
│                      Serving Layer                               │
├─────────────────────────┬────────────────────────────────────────┤
│   Streamlit Dashboard   │   LLM Query Interface                  │
│   - Hospital Quality    │   - Natural Language SQL               │
│   - Drug Safety         │   - Groq API Integration               │
│   - Data Quality        │   - Query Generation                   │
└─────────────────────────┴────────────────────────────────────────┘
```

## Component Details

### 1. Data Ingestion (Airflow)

**CMS Data Extractor** (`cms_extractor.py`)
- Pulls data from CMS Hospital Compare API
- Datasets: hospitals, infections, readmissions, timely_care
- Handles pagination (10,000 record limit per request)
- Saves as partitioned Parquet files

**FDA Data Extractor** (`fda_extractor.py`)
- Pulls adverse events from OpenFDA API
- Rate limiting: 240 requests/minute
- Flattens nested JSON structure
- Date-based incremental loading

### 2. Storage (DuckDB + Parquet)

**Lakehouse Pattern**
- Bronze: Raw Parquet files (append-only)
- Silver/Gold: DuckDB tables (ACID transactions)
- Benefits:
  - Cheap storage (Parquet compression)
  - Fast queries (DuckDB columnar engine)
  - No external dependencies

**Partitioning Strategy**
```
lakehouse/
├── bronze/
│   └── cms_hospitals/
│       ├── dt=2024-01-20/data.parquet
│       ├── dt=2024-01-21/data.parquet
│       └── dt=2024-01-22/data.parquet
```

### 3. Transformation (dbt)

**Bronze Models** (Views)
- Read Parquet with `read_parquet()` function
- Union all partitions with `union_by_name=true`
- Minimal transformations (schema validation)

**Silver Models** (Tables)
- Materialized tables for performance
- Deduplication via window functions
- Type casting and standardization
- Referential integrity checks

**Gold Models** (Tables/Incremental)
- Dimensions with SCD Type 2 tracking
- Incremental facts for performance
- Pre-aggregated marts for dashboards

### 4. Data Quality (Great Expectations)

**Validation Checkpoints**
- Bronze: Schema completeness, required fields
- Silver: Data types, value ranges, uniqueness
- Gold: Referential integrity, business rules

**Failure Handling**
- Warning: Log and continue
- Error: Stop pipeline, send alert
- Results tracked in data quality dashboard

### 5. Orchestration (Airflow)

**DAG Dependencies**
```
cms_ingestion ─┐
               ├─> dbt_transformation -> data_quality_validation
fda_ingestion ─┘
```

**Scheduling**
- Ingestion: Daily at 1 AM
- Transformation: Daily at 2 AM
- Quality: Daily at 4 AM

### 6. Application Layer

**Streamlit Dashboard**
- Interactive visualizations (Plotly)
- Real-time queries to DuckDB
- No data caching (always fresh)

**LLM Query Interface**
- Groq API for SQL generation
- Schema-aware prompting
- Query validation before execution

## Data Flow Example

**Hospital Quality Query**

1. User asks: "Which hospitals in Arizona have high CLABSI rates?"

2. LLM generates SQL:
```sql
SELECT 
    h.hospital_name,
    f.sir_score as clabsi_rate
FROM gold.fact_hospital_quality f
JOIN gold.dim_hospital h ON f.hospital_key = h.hospital_sk
WHERE h.state = 'AZ' 
  AND f.infection_category = 'Central Line Associated BSI'
  AND h.is_current = TRUE
ORDER BY f.sir_score DESC
LIMIT 10
```

3. DuckDB executes query against gold tables

4. Results rendered in Streamlit with visualization

## Scalability Considerations

### Current Design (Single Node)
- Handles ~10K hospitals × 50 metrics = 500K records
- Supports ~5K drugs × 100K events = 500M records
- DuckDB can handle billions of rows on single machine

### Future Scale-Out Options
- Migrate to Snowflake/BigQuery for cloud scale
- Replace Airflow LocalExecutor with Celery
- Implement data partitioning by state/region
- Add caching layer (Redis) for dashboards

## Security

### Data Access
- DuckDB in read-only mode for dashboard
- No PHI/PII in dataset (public CMS/FDA data)
- API keys in environment variables

### Network
- All services in Docker network
- Only Airflow UI and Streamlit exposed

## Monitoring

### Airflow
- DAG success/failure metrics
- Task duration tracking
- Email alerts on failures

### Data Quality
- Great Expectations validation results
- Data quality dashboard in Streamlit
- Historical trend tracking

### Application
- Streamlit health endpoint
- Query performance logging