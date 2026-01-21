"""
Unit tests for FDA data extractor
"""

import pytest
import pandas as pd
from unittest.mock import Mock, patch
import sys
sys.path.insert(0, '/opt/airflow/plugins')

from operators.fda_extractor import FDADataExtractor


class TestFDADataExtractor:
    """Test FDA adverse events extraction"""
    
    @pytest.fixture
    def extractor(self, tmp_path):
        """Create extractor instance"""
        return FDADataExtractor(output_base_path=str(tmp_path))
    
    @pytest.fixture
    def mock_fda_response(self):
        """Mock FDA API response"""
        return {
            'meta': {'results': {'total': 2}},
            'results': [
                {
                    'safetyreportid': '12345',
                    'receivedate': '20240115',
                    'serious': '1',
                    'patient': {
                        'patientonsetage': '45',
                        'patientsex': '1',
                        'drug': [{
                            'medicinalproduct': 'ASPIRIN',
                            'drugindication': 'PAIN'
                        }],
                        'reaction': [{
                            'reactionmeddrapt': 'NAUSEA'
                        }]
                    }
                },
                {
                    'safetyreportid': '12346',
                    'receivedate': '20240116',
                    'serious': '2',
                    'patient': {
                        'patientonsetage': '62',
                        'patientsex': '2',
                        'drug': [{
                            'medicinalproduct': 'METFORMIN',
                            'drugindication': 'DIABETES'
                        }],
                        'reaction': [{
                            'reactionmeddrapt': 'HEADACHE'
                        }]
                    }
                }
            ]
        }
    
    def test_extract_adverse_events(self, extractor, mock_fda_response):
        """Test adverse events extraction"""
        with patch.object(extractor.session, 'get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_fda_response
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            df = extractor.extract_adverse_events(
                start_date='20240101',
                end_date='20240131',
                limit=100
            )
            
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 2
            assert 'safetyreportid' in df.columns
    
    def test_flatten_adverse_events(self, extractor):
        """Test flattening of nested JSON structure"""
        nested_df = pd.DataFrame([{
            'safetyreportid': '12345',
            'receivedate': '20240115',
            'serious': '1',
            'patient': {
                'patientonsetage': '45',
                'patientsex': '1',
                'drug': [{
                    'medicinalproduct': 'ASPIRIN',
                    'drugindication': 'PAIN'
                }],
                'reaction': [{
                    'reactionmeddrapt': 'NAUSEA'
                }]
            }
        }])
        
        flat_df = extractor.flatten_adverse_events(nested_df)
        
        assert isinstance(flat_df, pd.DataFrame)
        assert 'drug_name' in flat_df.columns
        assert 'patient_age' in flat_df.columns
        assert flat_df['drug_name'].iloc[0] == 'ASPIRIN'
    
    def test_rate_limiting(self, extractor):
        """Test that rate limiting works"""
        import time
        
        # Should not raise error
        for _ in range(5):
            extractor._rate_limit()
        
        # Verify request times are tracked
        assert len(extractor.request_times) == 5