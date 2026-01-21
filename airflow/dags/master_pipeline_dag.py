"""
Master Pipeline DAG
Orchestrates the complete end-to-end data pipeline
"""

from airflow import DAG
from airflow.operators.trigger_dagrun import TriggerDagRunOperator
from airflow.sensors.external_task import ExternalTaskSensor
from airflow.utils.dates import days_ago
from datetime import timedelta

default_args = {
    'owner': 'data-engineering',
    'depends_on_past': False,
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'master_mediquality_pipeline',
    default_args=default_args,
    description='Master orchestration for complete MediQuality data pipeline',
    schedule_interval='0 1 * * *',  # Run at 1 AM daily
    start_date=days_ago(1),
    catchup=False,
    tags=['master', 'orchestration'],
) as dag:
    
    # Trigger CMS ingestion
    trigger_cms = TriggerDagRunOperator(
        task_id='trigger_cms_ingestion',
        trigger_dag_id='cms_data_ingestion',
        wait_for_completion=True,
        poke_interval=30,
    )
    
    # Trigger FDA ingestion
    trigger_fda = TriggerDagRunOperator(
        task_id='trigger_fda_ingestion',
        trigger_dag_id='fda_data_ingestion',
        wait_for_completion=True,
        poke_interval=30,
    )
    
    # Wait for both ingestion DAGs to complete
    # Then trigger transformations
    trigger_dbt = TriggerDagRunOperator(
        task_id='trigger_dbt_transformation',
        trigger_dag_id='dbt_transformation',
        wait_for_completion=True,
        poke_interval=30,
    )
    
    # Finally run data quality checks
    trigger_quality = TriggerDagRunOperator(
        task_id='trigger_data_quality',
        trigger_dag_id='data_quality_validation',
        wait_for_completion=True,
        poke_interval=30,
    )
    
    # Define pipeline flow
    [trigger_cms, trigger_fda] >> trigger_dbt >> trigger_quality