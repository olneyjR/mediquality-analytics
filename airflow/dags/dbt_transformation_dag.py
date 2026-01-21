"""
dbt Transformation DAG
Runs dbt models from Bronze -> Silver -> Gold
"""

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from datetime import timedelta
import subprocess
import json

default_args = {
    'owner': 'data-engineering',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}


def parse_dbt_results(results_path: str = '/opt/airflow/dbt_project/target/run_results.json'):
    """Parse dbt run results and log summary"""
    try:
        with open(results_path, 'r') as f:
            results = json.load(f)
        
        total = len(results['results'])
        success = sum(1 for r in results['results'] if r['status'] == 'success')
        error = sum(1 for r in results['results'] if r['status'] == 'error')
        skipped = sum(1 for r in results['results'] if r['status'] == 'skipped')
        
        print(f"\n{'='*60}")
        print("DBT RUN SUMMARY")
        print(f"{'='*60}")
        print(f"Total models: {total}")
        print(f"✅ Success: {success}")
        print(f"❌ Error: {error}")
        print(f"⏭️  Skipped: {skipped}")
        print(f"{'='*60}\n")
        
        if error > 0:
            print("Failed models:")
            for result in results['results']:
                if result['status'] == 'error':
                    print(f"  - {result['unique_id']}")
                    if 'message' in result:
                        print(f"    Error: {result['message']}")
            
            raise Exception(f"dbt run had {error} errors")
            
    except FileNotFoundError:
        print(f"Warning: Could not find dbt results at {results_path}")
    except Exception as e:
        print(f"Error parsing dbt results: {e}")
        raise


with DAG(
    'dbt_transformation',
    default_args=default_args,
    description='Transform data through Bronze/Silver/Gold layers using dbt',
    schedule_interval='0 2 * * *',  # Run at 2 AM daily, after ingestion
    start_date=days_ago(1),
    catchup=False,
    tags=['transformation', 'dbt'],
) as dag:
    
    # Install dbt dependencies
    dbt_deps = BashOperator(
        task_id='dbt_deps',
        bash_command='cd /opt/airflow/dbt_project && dbt deps',
    )
    
    # Run bronze layer models (views over raw parquet)
    dbt_run_bronze = BashOperator(
        task_id='dbt_run_bronze',
        bash_command='cd /opt/airflow/dbt_project && dbt run --select bronze',
    )
    
    # Test bronze layer
    dbt_test_bronze = BashOperator(
        task_id='dbt_test_bronze',
        bash_command='cd /opt/airflow/dbt_project && dbt test --select bronze',
    )
    
    # Run silver layer models (cleaned staging tables)
    dbt_run_silver = BashOperator(
        task_id='dbt_run_silver',
        bash_command='cd /opt/airflow/dbt_project && dbt run --select silver',
    )
    
    # Test silver layer
    dbt_test_silver = BashOperator(
        task_id='dbt_test_silver',
        bash_command='cd /opt/airflow/dbt_project && dbt test --select silver',
    )
    
    # Run gold dimensions
    dbt_run_gold_dims = BashOperator(
        task_id='dbt_run_gold_dimensions',
        bash_command='cd /opt/airflow/dbt_project && dbt run --select gold.dimensions',
    )
    
    # Run gold facts
    dbt_run_gold_facts = BashOperator(
        task_id='dbt_run_gold_facts',
        bash_command='cd /opt/airflow/dbt_project && dbt run --select gold.facts',
    )
    
    # Run gold marts
    dbt_run_gold_marts = BashOperator(
        task_id='dbt_run_gold_marts',
        bash_command='cd /opt/airflow/dbt_project && dbt run --select gold.marts',
    )
    
    # Test gold layer
    dbt_test_gold = BashOperator(
        task_id='dbt_test_gold',
        bash_command='cd /opt/airflow/dbt_project && dbt test --select gold',
    )
    
    # Generate documentation
    dbt_docs_generate = BashOperator(
        task_id='dbt_docs_generate',
        bash_command='cd /opt/airflow/dbt_project && dbt docs generate',
    )
    
    # Parse and log results
    parse_results = PythonOperator(
        task_id='parse_dbt_results',
        python_callable=parse_dbt_results,
    )
    
    # Define dependencies
    dbt_deps >> dbt_run_bronze >> dbt_test_bronze
    dbt_test_bronze >> dbt_run_silver >> dbt_test_silver
    dbt_test_silver >> dbt_run_gold_dims >> dbt_run_gold_facts >> dbt_run_gold_marts
    dbt_run_gold_marts >> dbt_test_gold >> dbt_docs_generate >> parse_results