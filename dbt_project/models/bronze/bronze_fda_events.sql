{{
  config(
    materialized='view',
    tags=['bronze', 'fda']
  )
}}

/*
Bronze layer view for FDA Adverse Events
*/

SELECT
    *,
    {{ dbt_utils.generate_surrogate_key([
        'safetyreportid',
        'drug_sequence'
    ]) }} as _row_hash

FROM read_parquet('/opt/airflow/lakehouse/bronze/fda_adverse_events/*/data.parquet', union_by_name=true)

WHERE safetyreportid IS NOT NULL