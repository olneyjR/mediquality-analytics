"""
Simplified Data Quality Validation DAG
Basic checks without Great Expectations
"""

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from datetime import timedelta
import duckdb
from pathlib import Path

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}


def validate_bronze(**context):
    """Simple bronze layer validation"""
    print("Validating Bronze Layer...")
    
    conn = duckdb.connect("/opt/airflow/lakehouse/mediquality.duckdb")
    
    checks = []
    
    # Check bronze tables exist and have data
    tables = ["bronze_cms_hospitals", "bronze_cms_infections", "bronze_fda_events"]
    
    for table in tables:
        try:
            count = conn.execute(f"SELECT COUNT(*) FROM main_bronze.{table}").fetchone()[0]
            if count > 0:
                print(f"✅ {table}: {count:,} rows")
                checks.append(True)
            else:
                print(f"❌ {table}: 0 rows")
                checks.append(False)
        except Exception as e:
            print(f"❌ {table}: {e}")
            checks.append(False)
    
    if not all(checks):
        raise Exception("Bronze validation failed - some tables empty or missing")
    
    print("✅ Bronze layer validation passed")
    return {"success": True, "tables_checked": len(tables)}


def validate_silver(**context):
    """Simple silver layer validation"""
    print("Validating Silver Layer...")
    
    conn = duckdb.connect("/opt/airflow/lakehouse/mediquality.duckdb")
    
    checks = []
    tables = ["stg_cms_hospitals", "stg_cms_infections", "stg_fda_events"]
    
    for table in tables:
        try:
            count = conn.execute(f"SELECT COUNT(*) FROM main_silver.{table}").fetchone()[0]
            if count > 0:
                print(f"✅ {table}: {count:,} rows")
                checks.append(True)
            else:
                print(f"❌ {table}: 0 rows")
                checks.append(False)
        except Exception as e:
            print(f"❌ {table}: {e}")
            checks.append(False)
    
    if not all(checks):
        raise Exception("Silver validation failed")
    
    print("✅ Silver layer validation passed")
    return {"success": True, "tables_checked": len(tables)}


def validate_gold(**context):
    """Simple gold layer validation"""
    print("Validating Gold Layer...")
    
    conn = duckdb.connect("/opt/airflow/lakehouse/mediquality.duckdb")
    
    checks = []
    tables = ["dim_date", "dim_hospital", "dim_drug", "fact_adverse_events", "fact_hospital_quality"]
    
    for table in tables:
        try:
            count = conn.execute(f"SELECT COUNT(*) FROM main_gold.{table}").fetchone()[0]
            if count > 0:
                print(f"✅ {table}: {count:,} rows")
                checks.append(True)
            else:
                print(f"❌ {table}: 0 rows")
                checks.append(False)
        except Exception as e:
            print(f"❌ {table}: {e}")
            checks.append(False)
    
    if not all(checks):
        raise Exception("Gold validation failed")
    
    print("✅ Gold layer validation passed")
    return {"success": True, "tables_checked": len(tables)}


with DAG(
    "data_quality_validation",
    default_args=default_args,
    description="Validate data quality across all layers",
    schedule_interval=None,
    start_date=days_ago(1),
    catchup=False,
    tags=["quality", "validation"],
) as dag:
    
    validate_bronze_task = PythonOperator(
        task_id="validate_bronze_layer",
        python_callable=validate_bronze,
    )
    
    validate_silver_task = PythonOperator(
        task_id="validate_silver_layer",
        python_callable=validate_silver,
    )
    
    validate_gold_task = PythonOperator(
        task_id="validate_gold_layer",
        python_callable=validate_gold,
    )
    
    validate_bronze_task >> validate_silver_task >> validate_gold_task