"""
DuckDB connection utility for Streamlit app
"""

import duckdb
import pandas as pd
from typing import List, Dict, Any
import os


class DuckDBConnector:
    """Manage DuckDB connection and queries"""
    
    def __init__(self, db_path: str = '/app/lakehouse/mediquality.duckdb'):
        """
        Initialize DuckDB connector
        
        Args:
            db_path: Path to DuckDB database file
        """
        self.db_path = db_path
        self.conn = None
    
    def connect(self):
        """Establish connection to DuckDB"""
        if self.conn is None:
            self.conn = duckdb.connect(self.db_path, read_only=True)
        return self.conn
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """
        Execute SQL query and return results as DataFrame
        
        Args:
            query: SQL query string
        
        Returns:
            pandas DataFrame with results
        """
        conn = self.connect()
        return conn.execute(query).df()
    
    def get_table_info(self, schema: str = 'gold') -> pd.DataFrame:
        """Get list of tables in a schema"""
        query = f"""
        SELECT 
            table_name,
            COUNT(*) as column_count
        FROM information_schema.columns
        WHERE table_schema = '{schema}'
        GROUP BY table_name
        ORDER BY table_name
        """
        return self.execute_query(query)
    
    def get_table_preview(self, table_name: str, limit: int = 5) -> pd.DataFrame:
        """Get preview of table data"""
        query = f"SELECT * FROM {table_name} LIMIT {limit}"
        return self.execute_query(query)
    
    def get_table_stats(self, table_name: str) -> Dict[str, Any]:
        """Get basic statistics about a table"""
        count_query = f"SELECT COUNT(*) as row_count FROM {table_name}"
        row_count = self.execute_query(count_query)['row_count'].iloc[0]
        
        cols_query = f"""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_name = '{table_name.split('.')[-1]}'
        """
        columns = self.execute_query(cols_query)
        
        return {
            'row_count': row_count,
            'column_count': len(columns),
            'columns': columns.to_dict('records')
        }
    
    def validate_query(self, query: str) -> tuple[bool, str]:
        """
        Validate SQL query without executing
        
        Returns:
            (is_valid, error_message)
        """
        try:
            conn = self.connect()
            # Use EXPLAIN to validate without executing
            conn.execute(f"EXPLAIN {query}")
            return True, ""
        except Exception as e:
            return False, str(e)
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            self.conn = None