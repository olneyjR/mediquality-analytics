"""
LLM-powered natural language to SQL query generator
Uses Groq API (or Ollama for local) to generate DuckDB SQL
"""

import os
from typing import Dict, List, Optional
import json

# Try Groq first, fall back to Ollama
try:
    from groq import Groq
    USE_GROQ = True
except ImportError:
    import requests
    USE_GROQ = False


class LLMQueryGenerator:
    """Generate SQL queries from natural language using LLM"""
    
    def __init__(self, db_schema_path: str = None):
        """
        Initialize LLM query generator
        
        Args:
            db_schema_path: Path to JSON file with database schema info
        """
        if USE_GROQ:
            self.client = Groq(api_key=os.getenv('GROQ_API_KEY'))
            self.model = "mixtral-8x7b-32768"
        else:
            self.ollama_url = "http://localhost:11434/api/generate"
            self.model = "llama2"
        
        # Load schema information
        self.schema = self._load_schema(db_schema_path)
        self.system_prompt = self._build_system_prompt()
    
    def _load_schema(self, schema_path: str = None) -> Dict:
        """Load database schema information"""
        # Default schema if no file provided
        default_schema = {
            "tables": {
                "gold.dim_hospital": {
                    "description": "Hospital dimension with SCD Type 2 history",
                    "columns": {
                        "hospital_sk": "Surrogate key",
                        "hospital_id": "CMS Certification Number (CCN)",
                        "hospital_name": "Hospital name",
                        "city": "City",
                        "state": "State code (2-letter)",
                        "hospital_type": "Type of hospital",
                        "ownership_type": "Ownership category",
                        "overall_rating": "CMS star rating (1-5)",
                        "is_current": "Boolean - current version flag"
                    }
                },
                "gold.dim_drug": {
                    "description": "Drug dimension from FDA data",
                    "columns": {
                        "drug_sk": "Surrogate key",
                        "drug_name": "Drug name",
                        "common_indications": "Common uses"
                    }
                },
                "gold.fact_hospital_quality": {
                    "description": "Hospital infection quality metrics",
                    "columns": {
                        "hospital_key": "FK to dim_hospital",
                        "measure_id": "Infection measure identifier",
                        "infection_category": "Type of infection",
                        "sir_score": "Standardized Infection Ratio (lower is better)",
                        "compared_to_national": "Performance vs national benchmark"
                    }
                },
                "gold.fact_adverse_events": {
                    "description": "Drug adverse event reports",
                    "columns": {
                        "event_key": "Surrogate key",
                        "drug_key": "FK to dim_drug",
                        "serious_event_count": "1 if serious, 0 otherwise",
                        "death_count": "1 if resulted in death",
                        "severity_score": "1-5 severity rating"
                    }
                },
                "gold.mart_hospital_safety_scorecard": {
                    "description": "Pre-aggregated hospital safety metrics",
                    "columns": {
                        "hospital_id": "Hospital identifier",
                        "hospital_name": "Hospital name",
                        "state": "State",
                        "clabsi_sir": "CLABSI infection ratio",
                        "cauti_sir": "CAUTI infection ratio",
                        "overall_safety_score": "Composite safety score",
                        "safety_rating": "Text rating (Excellent/Good/Average/etc)"
                    }
                },
                "gold.mart_drug_risk_profile": {
                    "description": "Pre-aggregated drug safety metrics",
                    "columns": {
                        "drug_name": "Drug name",
                        "total_adverse_events": "Count of all events",
                        "serious_events": "Count of serious events",
                        "death_reports": "Count of deaths",
                        "fatality_rate": "Percentage of events resulting in death",
                        "risk_classification": "High/Moderate/Low Risk"
                    }
                }
            }
        }
        
        if schema_path and os.path.exists(schema_path):
            with open(schema_path, 'r') as f:
                return json.load(f)
        
        return default_schema
    
    def _build_system_prompt(self) -> str:
        """Build system prompt with schema information"""
        
        schema_description = "Database Schema:\n\n"
        
        for table_name, table_info in self.schema['tables'].items():
            schema_description += f"Table: {table_name}\n"
            schema_description += f"Description: {table_info['description']}\n"
            schema_description += "Columns:\n"
            
            for col_name, col_desc in table_info['columns'].items():
                schema_description += f"  - {col_name}: {col_desc}\n"
            
            schema_description += "\n"
        
        system_prompt = f"""You are an expert SQL query generator for a healthcare analytics database using DuckDB.

{schema_description}

Important Guidelines:
1. Generate valid DuckDB SQL syntax
2. Use appropriate JOINs when combining tables
3. For hospital queries, JOIN dim_hospital with is_current = TRUE to get latest version
4. Always use meaningful column aliases
5. Add appropriate WHERE clauses for filtering
6. Use aggregation functions (COUNT, AVG, SUM) when appropriate
7. Include ORDER BY and LIMIT for top-N queries
8. Format query for readability with proper indentation

Return ONLY the SQL query, no explanations or markdown formatting.
"""
        
        return system_prompt
    
    def generate_query(self, natural_language: str) -> str:
        """
        Generate SQL query from natural language question
        
        Args:
            natural_language: User's question in plain English
        
        Returns:
            SQL query string
        """
        if USE_GROQ:
            return self._generate_with_groq(natural_language)
        else:
            return self._generate_with_ollama(natural_language)
    
    def _generate_with_groq(self, question: str) -> str:
        """Generate query using Groq API"""
        
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": question}
        ]
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,  # Low temperature for deterministic SQL
            max_tokens=1000,
        )
        
        query = response.choices[0].message.content.strip()
        
        # Clean up any markdown formatting
        query = query.replace('```sql', '').replace('```', '').strip()
        
        return query
    
    def _generate_with_ollama(self, question: str) -> str:
        """Generate query using local Ollama"""
        
        prompt = f"{self.system_prompt}\n\nUser Question: {question}\n\nSQL Query:"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1
            }
        }
        
        response = requests.post(self.ollama_url, json=payload)
        response.raise_for_status()
        
        query = response.json()['response'].strip()
        query = query.replace('```sql', '').replace('```', '').strip()
        
        return query
    
    def generate_with_explanation(self, natural_language: str) -> Dict[str, str]:
        """
        Generate SQL query with explanation
        
        Returns:
            dict with 'query' and 'explanation' keys
        """
        # First get the query
        query = self.generate_query(natural_language)
        
        # Then ask for explanation
        explanation_prompt = f"""Given this SQL query:

{query}

Provide a brief explanation of what this query does and what insights it will provide.
Keep it under 2 sentences."""
        
        if USE_GROQ:
            messages = [
                {"role": "user", "content": explanation_prompt}
            ]
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,
                max_tokens=200,
            )
            
            explanation = response.choices[0].message.content.strip()
        else:
            payload = {
                "model": self.model,
                "prompt": explanation_prompt,
                "stream": False
            }
            
            response = requests.post(self.ollama_url, json=payload)
            explanation = response.json()['response'].strip()
        
        return {
            'query': query,
            'explanation': explanation
        }


# Example usage
if __name__ == "__main__":
    generator = LLMQueryGenerator()
    
    # Test queries
    questions = [
        "Which hospitals in Arizona have the highest CLABSI rates?",
        "Show me the top 10 drugs by number of serious adverse events",
        "What is the average safety score for hospitals by state?",
        "List hospitals with 'Excellent' safety ratings in California"
    ]
    
    for q in questions:
        print(f"\nQuestion: {q}")
        result = generator.generate_with_explanation(q)
        print(f"\nSQL:\n{result['query']}")
        print(f"\nExplanation: {result['explanation']}")
        print("-" * 80)