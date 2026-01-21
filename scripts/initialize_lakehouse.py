"""
Initialize Great Expectations data context and create initial expectations
"""

import great_expectations as gx
from pathlib import Path
import json

def initialize_great_expectations():
    """Initialize GE data context"""
    
    # Create data context
    context = gx.get_context(
        project_root_dir="/opt/airflow/great_expectations"
    )
    
    # Add DuckDB datasource
    datasource_config = {
        "name": "mediquality_duckdb",
        "class_name": "Datasource",
        "execution_engine": {
            "class_name": "SqlAlchemyExecutionEngine",
            "connection_string": "duckdb:////opt/airflow/lakehouse/mediquality.duckdb"
        },
        "data_connectors": {
            "default_runtime_data_connector": {
                "class_name": "RuntimeDataConnector",
                "batch_identifiers": ["default_identifier_name"]
            },
            "default_inferred_data_connector": {
                "class_name": "InferredAssetSqlDataConnector",
                "include_schema_name": True
            }
        }
    }
    
    context.add_datasource(**datasource_config)
    
    print("✅ Great Expectations initialized successfully")
    return context


def create_bronze_hospital_expectations(context):
    """Create expectations for bronze CMS hospitals data"""
    
    # Create expectation suite
    suite = context.add_expectation_suite(
        expectation_suite_name="bronze_cms_hospitals_suite"
    )
    
    # Get validator
    batch_request = {
        "datasource_name": "mediquality_duckdb",
        "data_connector_name": "default_inferred_data_connector",
        "data_asset_name": "bronze.bronze_cms_hospitals"
    }
    
    validator = context.get_validator(
        batch_request=batch_request,
        expectation_suite_name="bronze_cms_hospitals_suite"
    )
    
    # Add expectations
    validator.expect_table_row_count_to_be_between(min_value=1000, max_value=10000)
    validator.expect_column_values_to_not_be_null(column="facility_id")
    validator.expect_column_values_to_not_be_null(column="facility_name")
    validator.expect_column_values_to_not_be_null(column="_ingestion_timestamp")
    validator.expect_column_values_to_be_in_set(
        column="state",
        value_set=['AL','AK','AZ','AR','CA','CO','CT','DE','FL','GA','HI','ID','IL','IN','IA','KS','KY','LA','ME','MD','MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH','OK','OR','PA','RI','SC','SD','TN','TX','UT','VT','VA','WA','WV','WI','WY','DC','PR','VI','GU']
    )
    
    validator.save_expectation_suite(discard_failed_expectations=False)
    
    print("✅ Created bronze_cms_hospitals_suite")
    return suite


def create_silver_hospital_expectations(context):
    """Create expectations for silver hospitals data"""
    
    suite = context.add_expectation_suite(
        expectation_suite_name="silver_hospitals_suite"
    )
    
    batch_request = {
        "datasource_name": "mediquality_duckdb",
        "data_connector_name": "default_inferred_data_connector",
        "data_asset_name": "silver.stg_cms_hospitals"
    }
    
    validator = context.get_validator(
        batch_request=batch_request,
        expectation_suite_name="silver_hospitals_suite"
    )
    
    # Silver layer should have stricter quality rules
    validator.expect_table_row_count_to_be_between(min_value=1000)
    validator.expect_column_values_to_be_unique(column="hospital_id")
    validator.expect_column_values_to_not_be_null(column="hospital_id")
    validator.expect_column_values_to_not_be_null(column="hospital_name")
    validator.expect_column_values_to_not_be_null(column="state")
    validator.expect_column_values_to_not_be_null(column="city")
    
    # Data type validations
    validator.expect_column_values_to_be_in_type_list(
        column="overall_rating",
        type_list=["INTEGER", "BIGINT"]
    )
    
    # Business rule validations
    validator.expect_column_values_to_be_between(
        column="overall_rating",
        min_value=1,
        max_value=5,
        mostly=0.95  # Allow 5% null values
    )
    
    validator.save_expectation_suite(discard_failed_expectations=False)
    
    print("✅ Created silver_hospitals_suite")
    return suite


def create_silver_infections_expectations(context):
    """Create expectations for silver infections data"""
    
    suite = context.add_expectation_suite(
        expectation_suite_name="silver_infections_suite"
    )
    
    batch_request = {
        "datasource_name": "mediquality_duckdb",
        "data_connector_name": "default_inferred_data_connector",
        "data_asset_name": "silver.stg_cms_infections"
    }
    
    validator = context.get_validator(
        batch_request=batch_request,
        expectation_suite_name="silver_infections_suite"
    )
    
    # Required fields
    validator.expect_column_values_to_not_be_null(column="hospital_id")
    validator.expect_column_values_to_not_be_null(column="measure_id")
    validator.expect_column_values_to_not_be_null(column="period_start_date")
    validator.expect_column_values_to_not_be_null(column="infection_category")
    
    # SIR score validations (should be positive, typically < 5)
    validator.expect_column_values_to_be_between(
        column="score",
        min_value=0,
        max_value=10,
        mostly=0.99
    )
    
    # Date validations
    validator.expect_column_values_to_be_between(
        column="period_start_date",
        min_value="2015-01-01",
        max_value="2030-12-31"
    )
    
    # Referential integrity
    validator.expect_column_values_to_be_in_set(
        column="infection_category",
        value_set=[
            'Central Line Associated BSI',
            'Catheter Associated UTI',
            'Surgical Site Infection',
            'C. difficile Infection',
            'MRSA Bacteremia',
            'Other'
        ]
    )
    
    validator.save_expectation_suite(discard_failed_expectations=False)
    
    print("✅ Created silver_infections_suite")
    return suite


def create_silver_fda_expectations(context):
    """Create expectations for silver FDA adverse events"""
    
    suite = context.add_expectation_suite(
        expectation_suite_name="silver_fda_events_suite"
    )
    
    batch_request = {
        "datasource_name": "mediquality_duckdb",
        "data_connector_name": "default_inferred_data_connector",
        "data_asset_name": "silver.stg_fda_events"
    }
    
    validator = context.get_validator(
        batch_request=batch_request,
        expectation_suite_name="silver_fda_events_suite"
    )
    
    # Required fields
    validator.expect_column_values_to_not_be_null(column="event_id")
    validator.expect_column_values_to_not_be_null(column="drug_name")
    validator.expect_column_values_to_not_be_null(column="receive_date")
    
    # Age validations
    validator.expect_column_values_to_be_between(
        column="patient_age_years",
        min_value=0,
        max_value=120,
        mostly=0.98
    )
    
    # Boolean flags
    validator.expect_column_values_to_be_in_set(
        column="patient_sex",
        value_set=['Male', 'Female', 'Unknown']
    )
    
    validator.expect_column_values_to_be_in_set(
        column="drug_role",
        value_set=['Suspect', 'Concomitant', 'Interacting', None]
    )
    
    validator.save_expectation_suite(discard_failed_expectations=False)
    
    print("✅ Created silver_fda_events_suite")
    return suite


def create_gold_quality_expectations(context):
    """Create expectations for gold layer quality metrics"""
    
    suite = context.add_expectation_suite(
        expectation_suite_name="gold_quality_metrics_suite"
    )
    
    batch_request = {
        "datasource_name": "mediquality_duckdb",
        "data_connector_name": "default_inferred_data_connector",
        "data_asset_name": "gold.fact_hospital_quality"
    }
    
    validator = context.get_validator(
        batch_request=batch_request,
        expectation_suite_name="gold_quality_metrics_suite"
    )
    
    # Fact table validations
    validator.expect_table_row_count_to_be_between(min_value=5000)
    
    # Keys should not be null
    validator.expect_column_values_to_not_be_null(column="hospital_key")
    validator.expect_column_values_to_not_be_null(column="measure_key")
    validator.expect_column_values_to_not_be_null(column="period_start_key")
    
    # Metrics validations
    validator.expect_column_values_to_be_between(
        column="sir_score",
        min_value=0,
        max_value=10,
        mostly=0.99
    )
    
    validator.expect_column_values_to_be_in_set(
        column="performance_flag",
        value_set=[-1, 0, 1, None]
    )
    
    validator.save_expectation_suite(discard_failed_expectations=False)
    
    print("✅ Created gold_quality_metrics_suite")
    return suite


def create_checkpoints(context):
    """Create checkpoints for automated validation"""
    
    # Bronze checkpoint
    bronze_checkpoint_config = {
        "name": "bronze_checkpoint",
        "config_version": 1.0,
        "class_name": "SimpleCheckpoint",
        "validations": [
            {
                "batch_request": {
                    "datasource_name": "mediquality_duckdb",
                    "data_connector_name": "default_inferred_data_connector",
                    "data_asset_name": "bronze.bronze_cms_hospitals"
                },
                "expectation_suite_name": "bronze_cms_hospitals_suite"
            }
        ]
    }
    
    context.add_checkpoint(**bronze_checkpoint_config)
    
    # Silver checkpoint
    silver_checkpoint_config = {
        "name": "silver_checkpoint",
        "config_version": 1.0,
        "class_name": "SimpleCheckpoint",
        "validations": [
            {
                "batch_request": {
                    "datasource_name": "mediquality_duckdb",
                    "data_connector_name": "default_inferred_data_connector",
                    "data_asset_name": "silver.stg_cms_hospitals"
                },
                "expectation_suite_name": "silver_hospitals_suite"
            },
            {
                "batch_request": {
                    "datasource_name": "mediquality_duckdb",
                    "data_connector_name": "default_inferred_data_connector",
                    "data_asset_name": "silver.stg_cms_infections"
                },
                "expectation_suite_name": "silver_infections_suite"
            },
            {
                "batch_request": {
                    "datasource_name": "mediquality_duckdb",
                    "data_connector_name": "default_inferred_data_connector",
                    "data_asset_name": "silver.stg_fda_events"
                },
                "expectation_suite_name": "silver_fda_events_suite"
            }
        ]
    }
    
    context.add_checkpoint(**silver_checkpoint_config)
    
    # Gold checkpoint
    gold_checkpoint_config = {
        "name": "gold_checkpoint",
        "config_version": 1.0,
        "class_name": "SimpleCheckpoint",
        "validations": [
            {
                "batch_request": {
                    "datasource_name": "mediquality_duckdb",
                    "data_connector_name": "default_inferred_data_connector",
                    "data_asset_name": "gold.fact_hospital_quality"
                },
                "expectation_suite_name": "gold_quality_metrics_suite"
            }
        ]
    }
    
    context.add_checkpoint(**gold_checkpoint_config)
    
    print("✅ Created validation checkpoints")


if __name__ == "__main__":
    # Initialize
    context = initialize_great_expectations()
    
    # Create expectation suites
    create_bronze_hospital_expectations(context)
    create_silver_hospital_expectations(context)
    create_silver_infections_expectations(context)
    create_silver_fda_expectations(context)
    create_gold_quality_expectations(context)
    
    # Create checkpoints
    create_checkpoints(context)
    
    print("\n✅ Great Expectations setup complete!")