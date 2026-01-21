#!/bin/bash

echo "Creating MediQuality Analytics Project Files..."

# Create placeholder files
touch airflow/dags/.gitkeep
touch airflow/plugins/operators/.gitkeep
touch dbt_project/models/bronze/.gitkeep
touch dbt_project/models/silver/.gitkeep
touch dbt_project/models/gold/dimensions/.gitkeep
touch app/utils/.gitkeep
touch scripts/.gitkeep

echo "✅ Directory structure created!"
echo ""
echo "Next steps:"
echo "1. Run: make setup"
echo "2. Run: make start"
echo "3. Wait 2-3 minutes for services to start"
echo "4. Open http://localhost:8080 (Airflow)"
echo "5. Open http://localhost:8501 (Streamlit)"