"""
Unit tests for CMS data extractor
"""

import pytest
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
import sys
sys.path.insert(0, '/opt/airflow/plugins')

from operators.cms_extractor import CMSDataExtractor


class TestCMSDataExtractor:
    """Test CMS data extraction functionality"""
    
    @pytest.fixture
    def extractor(self, tmp_path):
        """Create extractor instance with temp output path"""
        return CMSDataExtractor(output_base_path=str(tmp_path))
    
    @pytest.fixture
    def mock_api_response(self):
        """Mock CMS API response"""
        return {
            'results': [
                {
                    'facility_id': '050001',
                    'facility_name': 'Test Hospital',
                    'state': 'AZ',
                    'city': 'Phoenix',
                    'zip_code': '85001'
                },
                {
                    'facility_id': '050002',
                    'facility_name': 'Another Hospital',
                    'state': 'AZ',
                    'city': 'Tucson',
                    'zip_code': '85701'
                }
            ]
        }
    
    def test_extract_dataset_success(self, extractor, mock_api_response):
        """Test successful dataset extraction"""
        with patch.object(extractor.session, 'get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_api_response
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            df = extractor.extract_dataset('hospitals', limit=10)
            
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 2
            assert 'facility_id' in df.columns
            assert df['facility_id'].iloc[0] == '050001'
    
    def test_extract_dataset_invalid_key(self, extractor):
        """Test extraction with invalid dataset key"""
        with pytest.raises(ValueError, match="Unknown dataset"):
            extractor.extract_dataset('invalid_key')
    
    def test_save_to_bronze(self, extractor, tmp_path):
        """Test saving data to bronze layer"""
        df = pd.DataFrame({
            'facility_id': ['050001', '050002'],
            'facility_name': ['Test Hospital', 'Another Hospital']
        })
        
        output_path = extractor.save_to_bronze(df, 'hospitals', '2024-01-20')
        
        assert output_path.endswith('data.parquet')
        assert (tmp_path / 'cms_hospitals' / 'dt=2024-01-20' / 'data.parquet').exists()
    
    def test_metadata_columns_added(self, extractor, tmp_path):
        """Test that metadata columns are added to saved data"""
        df = pd.DataFrame({
            'facility_id': ['050001'],
            'facility_name': ['Test Hospital']
        })
        
        output_path = extractor.save_to_bronze(df, 'hospitals', '2024-01-20')
        
        # Read back and verify metadata
        saved_df = pd.read_parquet(output_path)
        assert '_ingestion_timestamp' in saved_df.columns
        assert '_source' in saved_df.columns
        assert '_dataset' in saved_df.columns
        assert saved_df['_source'].iloc[0] == 'cms_api'