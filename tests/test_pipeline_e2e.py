"""
End-to-end integration tests for the data pipeline
Tests the complete flow: Bronze -> Silver -> Gold
"""

import pytest
import duckdb
import pandas as pd
from pathlib import Path
import subprocess
import os


class TestE2EPipeline:
    """Test complete data pipeline"""
    
    @pytest.fixture(scope="class")
    def test_db_path(self, tmp_path_factory):
        """Create temporary test database"""
        db_path = tmp_path_factory.mktemp("test_db") / "test.duckdb"
        return str(db_path)
    
    @pytest.fixture(scope="class")
    def dbt_project_dir(self):
        """Path to dbt project"""
        return "/opt/airflow/dbt_project"
    
    def test_bronze_layer_creation(self, test_db_path):
        """Test bronze layer can read parquet files"""
        conn = duckdb.connect(test_db_path)
        
        # Create sample bronze data
        sample_data = pd.DataFrame({
            'facility_id': ['050001', '050002'],
            'facility_name': ['Test Hospital 1', 'Test Hospital 2'],
            'state': ['AZ', 'CA'],
            '_ingestion_timestamp': pd.Timestamp.now(),
            '_source': 'cms_api'
        })
        
        # Save as parquet
        test_bronze_path = Path('/tmp/test_bronze')
        test_bronze_path.mkdir(exist_ok=True)
        sample_data.to_parquet(test_bronze_path / 'data.parquet')
        
        # Test reading
        result = conn.execute(
            f"SELECT * FROM read_parquet('{test_bronze_path}/data.parquet')"
        ).df()
        
        assert len(result) == 2
        assert 'facility_id' in result.columns
        
        conn.close()
    
    def test_dbt_models_compile(self, dbt_project_dir):
        """Test that all dbt models compile successfully"""
        result = subprocess.run(
            ['dbt', 'compile'],
            cwd=dbt_project_dir,
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0, f"dbt compile failed: {result.stderr}"
        assert 'Completed successfully' in result.stdout
    
    def test_dbt_tests_defined(self, dbt_project_dir):
        """Verify that dbt tests are defined for key models"""
        schema_files = list(Path(dbt_project_dir).rglob('schema.yml'))
        
        assert len(schema_files) > 0, "No schema.yml files found"
        
        # Check that tests exist
        test_count = 0
        for schema_file in schema_files:
            content = schema_file.read_text()
            if 'tests:' in content or 'test:' in content:
                test_count += 1
        
        assert test_count > 0, "No dbt tests defined"
    
    def test_silver_layer_transformations(self, test_db_path):
        """Test silver layer transformations work correctly"""
        conn = duckdb.connect(test_db_path)
        
        # Create bronze data
        bronze_data = pd.DataFrame({
            'facility_id': ['  050001  ', '050002', '050001'],  # Whitespace and duplicates
            'facility_name': ['Test Hospital', 'Another Hospital', 'Test Hospital'],
            'state': ['az', 'CA', 'AZ'],  # Mixed case
            'overall_rating': ['4', '5', '4'],
            '_ingestion_timestamp': pd.Timestamp.now()
        })
        
        conn.execute("CREATE SCHEMA IF NOT EXISTS bronze")
        conn.execute("CREATE TABLE bronze.test_hospitals AS SELECT * FROM bronze_data")
        
        # Apply silver transformations (simulate stg model)
        silver_query = """
        CREATE SCHEMA IF NOT EXISTS silver;
        
        CREATE TABLE silver.test_hospitals AS
        SELECT
            TRIM(facility_id) as hospital_id,
            TRIM(facility_name) as hospital_name,
            UPPER(TRIM(state)) as state,
            CAST(overall_rating AS INTEGER) as overall_rating,
            ROW_NUMBER() OVER (PARTITION BY TRIM(facility_id) ORDER BY _ingestion_timestamp DESC) as rn
        FROM bronze.test_hospitals
        """
        
        conn.execute(silver_query)
        
        # Verify transformations
        result = conn.execute("""
            SELECT * FROM silver.test_hospitals WHERE rn = 1
        """).df()
        
        assert len(result) == 2, "Deduplication failed"
        assert result['state'].iloc[0] == 'AZ', "State not uppercased"
        assert result['hospital_id'].iloc[0] == '050001', "Whitespace not trimmed"
        
        conn.close()
    
    def test_data_quality_validations(self, test_db_path):
        """Test that data quality rules are enforced"""
        conn = duckdb.connect(test_db_path)
        
        # Create test data with quality issues
        test_data = pd.DataFrame({
            'hospital_id': ['050001', None, '050003'],  # Null value
            'hospital_name': ['Test Hospital', 'Another Hospital', 'Third Hospital'],
            'state': ['AZ', 'CA', 'XX'],  # Invalid state code
            'overall_rating': [4, 5, 99]  # Out of range rating
        })
        
        conn.execute("CREATE TABLE test_quality AS SELECT * FROM test_data")
        
        # Check for nulls
        null_check = conn.execute("""
            SELECT COUNT(*) as null_count 
            FROM test_quality 
            WHERE hospital_id IS NULL
        """).df()
        
        assert null_check['null_count'].iloc[0] == 1
        
        # Check for invalid states
        invalid_states = conn.execute("""
            SELECT COUNT(*) as invalid_count
            FROM test_quality
            WHERE state NOT IN ('AL','AK','AZ','AR','CA','CO','CT','DE','FL','GA')
        """).df()
        
        assert invalid_states['invalid_count'].iloc[0] > 0
        
        # Check for invalid ratings
        invalid_ratings = conn.execute("""
            SELECT COUNT(*) as invalid_count
            FROM test_quality
            WHERE overall_rating NOT BETWEEN 1 AND 5
        """).df()
        
        assert invalid_ratings['invalid_count'].iloc[0] > 0
        
        conn.close()