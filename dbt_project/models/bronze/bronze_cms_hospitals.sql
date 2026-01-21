{{
  config(
    materialized='view',
    tags=['bronze', 'cms']
  )
}}

/*
Bronze layer view for CMS Hospital General Information
Reads directly from Parquet files in lakehouse
*/

SELECT
    -- Original columns preserved as-is
    *,
    
    -- Add row hash for change detection
    {{ dbt_utils.generate_surrogate_key([
        'facility_id',
        'facility_name',
        'address',
        'citytown',
        'state',
        'zip_code'
    ]) }} as _row_hash

FROM read_parquet('/opt/airflow/lakehouse/bronze/cms_hospitals/*/data.parquet', union_by_name=true)

-- Basic data quality: exclude completely null rows
WHERE facility_id IS NOT NULL