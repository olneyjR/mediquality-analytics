"""
CMS Data Ingestion DAG
Daily ingestion of hospital quality data from CMS
"""

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from datetime import datetime, timedelta
import sys
sys.path.insert(0, '/opt/airflow/plugins')

from operators.cms_extractor import extract_cms_data

default_args = {
    'owner': 'data-engineering',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'cms_data_ingestion',
    default_args=default_args,
    description='Ingest hospital quality data from CMS API to Bronze layer',
    schedule_interval='@daily',
    start_date=days_ago(1),
    catchup=False,
    tags=['ingestion', 'bronze', 'cms'],
) as dag:
    
    # Extract hospital general information
    extract_hospitals = PythonOperator(
        task_id='extract_hospitals',
        python_callable=extract_cms_data,
        op_kwargs={
            'dataset': 'hospitals',
            'limit': None  # Set to small number for testing
        },
    )
    
    # Extract healthcare associated infections
    extract_infections = PythonOperator(
        task_id='extract_infections',
        python_callable=extract_cms_data,
        op_kwargs={
            'dataset': 'infections',
            'limit': None
        },
    )
    
    # Extract readmissions and deaths
    extract_readmissions = PythonOperator(
        task_id='extract_readmissions',
        python_callable=extract_cms_data,
        op_kwargs={
            'dataset': 'readmissions',
            'limit': None
        },
    )
    
    # Extract timely and effective care
    extract_timely_care = PythonOperator(
        task_id='extract_timely_care',
        python_callable=extract_cms_data,
        op_kwargs={
            'dataset': 'timely_care',
            'limit': None
        },
    )
    
    # All extractions can run in parallel
    [extract_hospitals, extract_infections, extract_readmissions, extract_timely_care]