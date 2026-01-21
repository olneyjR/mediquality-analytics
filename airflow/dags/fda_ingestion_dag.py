"""
FDA Adverse Events Ingestion DAG
Daily ingestion of drug adverse event data from OpenFDA
"""

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from datetime import datetime, timedelta
import sys
sys.path.insert(0, '/opt/airflow/plugins')

from operators.fda_extractor import extract_fda_data

default_args = {
    'owner': 'data-engineering',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'fda_data_ingestion',
    default_args=default_args,
    description='Ingest adverse event data from OpenFDA API to Bronze layer',
    schedule_interval='@daily',
    start_date=days_ago(1),
    catchup=False,
    tags=['ingestion', 'bronze', 'fda'],
) as dag:
    
    # Extract adverse events - NO DATE FILTER for diverse data
    extract_adverse_events = PythonOperator(
        task_id='extract_adverse_events',
        python_callable=extract_fda_data,
        op_kwargs={
            # Remove date filters to get diverse age groups
            'limit': 5000  # Get more records for better diversity
        },
    )