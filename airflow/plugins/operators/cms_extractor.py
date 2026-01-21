"""
CMS Data Extractor - Pull hospital quality data from CMS API
Datasets to ingest:
- Hospital General Information
- Healthcare Associated Infections (HAI)
- Readmissions and Deaths
- Timely and Effective Care
"""

import requests
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from datetime import datetime
from pathlib import Path
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class CMSDataExtractor:
    """Extract data from CMS Hospital Compare datasets"""
    
    # CMS Dataset IDs (these are actual CMS dataset identifiers)
    DATASETS = {
        'hospitals': 'xubh-q36u',  # Hospital General Information
        'infections': '77hc-ibv8',  # Healthcare Associated Infections
        'readmissions': '9n3s-kdb3',  # Readmissions and Deaths
        'timely_care': 'yv7e-xc69'   # Timely and Effective Care
    }
    
    BASE_URL = 'https://data.cms.gov/provider-data/api/1/datastore/query'
    
    def __init__(self, output_base_path: str = '/opt/airflow/lakehouse/bronze'):
        self.output_base_path = Path(output_base_path)
        self.session = requests.Session()
    
    def extract_dataset(self, dataset_key: str, limit: int = None) -> pd.DataFrame:
        dataset_id = self.DATASETS.get(dataset_key)
        if not dataset_id:
            raise ValueError(f"Unknown dataset: {dataset_key}")
        
        logger.info(f"Extracting CMS dataset: {dataset_key} (ID: {dataset_id})")
        
        url = f"{self.BASE_URL}/{dataset_id}/0"
        
        params = {
            'limit': limit or 1000,
            'format': 'json'
        }
        
        all_records = []
        
        # Just get one batch - no pagination for now
        response = self.session.get(url, params=params)
        response.raise_for_status()

        data = response.json()
        records = data.get('results', [])

        all_records.extend(records)
        logger.info(f"Fetched {len(records)} records")
        
        # Convert to DataFrame and return
        df = pd.DataFrame(all_records)
        logger.info(f"Extraction complete: {len(df)} total records")
        
        return df
    
    def save_to_bronze(self, df: pd.DataFrame, dataset_name: str, partition_date: str = None):
        """
        Save DataFrame to bronze layer as partitioned Parquet
        
        Args:
            df: DataFrame to save
            dataset_name: Name for the dataset (e.g., 'cms_hospitals')
            partition_date: Date partition (defaults to today)
        """
        if partition_date is None:
            partition_date = datetime.now().strftime('%Y-%m-%d')
        
        # Add metadata columns
        df['_ingestion_timestamp'] = datetime.now()
        df['_source'] = 'cms_api'
        df['_dataset'] = dataset_name
        
        # Create output path with date partition
        output_dir = self.output_base_path / f'cms_{dataset_name}' / f'dt={partition_date}'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / 'data.parquet'
        
        # Write as Parquet with compression
        table = pa.Table.from_pandas(df)
        pq.write_table(
            table,
            output_file,
            compression='snappy',
            use_dictionary=True
        )
        
        logger.info(f"Saved {len(df)} records to {output_file}")
        
        return str(output_file)
    
    def extract_and_save(self, dataset_key: str, limit: int = None) -> str:
        """
        Extract dataset and save to bronze layer
        
        Args:
            dataset_key: Key from DATASETS dict
            limit: Optional record limit
        
        Returns:
            Path to saved file
        """
        df = self.extract_dataset(dataset_key, limit=limit)
        output_path = self.save_to_bronze(df, dataset_key)
        return output_path


def extract_cms_data(dataset: str, limit: int = None) -> str:
    """
    Airflow task function to extract CMS data
    
    Args:
        dataset: Dataset key (hospitals, infections, readmissions, timely_care)
        limit: Optional record limit for testing
    
    Returns:
        Path to bronze layer file
    """
    extractor = CMSDataExtractor()
    return extractor.extract_and_save(dataset, limit=limit)