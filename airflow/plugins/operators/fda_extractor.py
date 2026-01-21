"""
OpenFDA Adverse Events Extractor
Pull drug adverse event data from FDA API
"""

import requests
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import logging
import time

logger = logging.getLogger(__name__)


class FDADataExtractor:
    """Extract adverse event data from OpenFDA API"""
    
    BASE_URL = 'https://api.fda.gov/drug/event.json'
    RATE_LIMIT_REQUESTS = 240  # per minute
    RATE_LIMIT_PERIOD = 60  # seconds
    
    def __init__(self, output_base_path: str = '/opt/airflow/lakehouse/bronze'):
        self.output_base_path = Path(output_base_path)
        self.session = requests.Session()
        self.request_times = []
    
    def _rate_limit(self):
        """Implement rate limiting"""
        now = time.time()
        # Remove requests older than rate limit period
        self.request_times = [t for t in self.request_times if now - t < self.RATE_LIMIT_PERIOD]
        
        if len(self.request_times) >= self.RATE_LIMIT_REQUESTS:
            sleep_time = self.RATE_LIMIT_PERIOD - (now - self.request_times[0])
            if sleep_time > 0:
                logger.info(f"Rate limit reached, sleeping for {sleep_time:.2f}s")
                time.sleep(sleep_time)
        
        self.request_times.append(now)
    
    def extract_adverse_events(
        self,
        start_date: str = None,
        end_date: str = None,
        limit: int = 1000
    ) -> pd.DataFrame:
        """
        Extract adverse events from FDA API
        
        Args:
            start_date: Start date (YYYYMMDD format)
            end_date: End date (YYYYMMDD format)
            limit: Number of records to fetch
        
        Returns:
            DataFrame with adverse events
        """
        # Default to last 30 days if no dates provided
        if not end_date:
            end_date = datetime.now().strftime('%Y%m%d')
        if not start_date:
            start_dt = datetime.now() - timedelta(days=30)
            start_date = start_dt.strftime('%Y%m%d')
        
        logger.info(f"Extracting FDA adverse events from {start_date} to {end_date}")
        
        # Build search query
        search_query = None
        
        all_records = []
        skip = 0
        batch_size = 100  # FDA API max limit per request
        
        while len(all_records) < limit:
            self._rate_limit()
            
            params = {
                'limit': min(batch_size, limit - len(all_records)),
                'skip': skip
            }
            
            try:
                response = self.session.get(self.BASE_URL, params=params)
                response.raise_for_status()
                
                data = response.json()
                results = data.get('results', [])
                
                if not results:
                    break
                
                all_records.extend(results)
                logger.info(f"Fetched {len(results)} records (total: {len(all_records)})")
                
                skip += len(results)
                
                # Check if we've reached the end
                meta = data.get('meta', {})
                total_results = meta.get('results', {}).get('total', 0)
                if skip >= total_results:
                    break
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"API request failed: {e}")
                break
        
        df = pd.DataFrame(all_records)
        logger.info(f"Extraction complete: {len(df)} total records")
        
        return df
    
    def flatten_adverse_events(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Flatten nested JSON structure from FDA API
        
        FDA adverse event records are deeply nested. This function
        extracts key fields into a flatter structure.
        """
        flattened_records = []
        
        for idx, row in df.iterrows():
            base_record = {
                'safetyreportid': row.get('safetyreportid'),
                'receivedate': row.get('receivedate'),
                'receiptdate': row.get('receiptdate'),
                'serious': row.get('serious'),
                'seriousnessdeath': row.get('seriousnessdeath'),
                'seriousnesslifethreatening': row.get('seriousnesslifethreatening'),
                'seriousnesshospitalization': row.get('seriousnesshospitalization'),
                'transmissiondate': row.get('transmissiondate'),
            }
            
            # Extract patient info
            patient = row.get('patient', {})
            base_record['patient_age'] = patient.get('patientonsetage')
            base_record['patient_age_unit'] = patient.get('patientonsetageunit')
            base_record['patient_sex'] = patient.get('patientsex')
            base_record['patient_weight'] = patient.get('patientweight')
            
            # Extract drugs (can have multiple drugs per event)
            drugs = patient.get('drug', [])
            for drug_idx, drug in enumerate(drugs):
                drug_record = base_record.copy()
                drug_record['drug_sequence'] = drug_idx + 1
                drug_record['drug_name'] = drug.get('medicinalproduct')
                drug_record['drug_indication'] = drug.get('drugindication')
                drug_record['drug_characterization'] = drug.get('drugcharacterization')
                
                # Extract reactions for this drug
                reactions = patient.get('reaction', [])
                if reactions:
                    drug_record['reactions'] = '|'.join([
                        r.get('reactionmeddrapt', '') for r in reactions
                    ])
                
                flattened_records.append(drug_record)
        
        return pd.DataFrame(flattened_records)
    
    def save_to_bronze(self, df: pd.DataFrame, dataset_name: str, partition_date: str = None):
        """Save DataFrame to bronze layer as partitioned Parquet"""
        if partition_date is None:
            partition_date = datetime.now().strftime('%Y-%m-%d')
        
        # Add metadata columns
        df['_ingestion_timestamp'] = datetime.now()
        df['_source'] = 'fda_api'
        df['_dataset'] = dataset_name
        
        # Create output path with date partition
        output_dir = self.output_base_path / f'fda_{dataset_name}' / f'dt={partition_date}'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / 'data.parquet'
        
        # Write as Parquet
        table = pa.Table.from_pandas(df)
        pq.write_table(
            table,
            output_file,
            compression='snappy',
            use_dictionary=True
        )
        
        logger.info(f"Saved {len(df)} records to {output_file}")
        
        return str(output_file)
    
    def extract_and_save(
        self,
        start_date: str = None,
        end_date: str = None,
        limit: int = 1000
    ) -> str:
        """Extract adverse events and save to bronze layer"""
        df = self.extract_adverse_events(start_date, end_date, limit)
        df_flat = self.flatten_adverse_events(df)
        output_path = self.save_to_bronze(df_flat, 'adverse_events')
        return output_path


def extract_fda_data(start_date: str = None, end_date: str = None, limit: int = 1000) -> str:
    """
    Airflow task function to extract FDA data
    
    Args:
        start_date: Start date in YYYYMMDD format
        end_date: End date in YYYYMMDD format
        limit: Number of records to extract
    
    Returns:
        Path to bronze layer file
    """
    extractor = FDADataExtractor()
    return extractor.extract_and_save(start_date, end_date, limit)