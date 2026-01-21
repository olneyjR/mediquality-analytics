{{
  config(
    materialized='table',
    tags=['silver', 'cms', 'staging']
  )
}}

WITH source AS (
    SELECT * FROM {{ ref('bronze_cms_infections') }}
),

cleaned AS (
    SELECT
        TRIM(facility_id) as hospital_id,
        TRIM(measure_id) as measure_id,
        STRPTIME(start_date, '%m/%d/%Y') as period_start_date,
        STRPTIME(end_date, '%m/%d/%Y') as period_end_date,
        TRIM(measure_name) as measure_name,
        TRIM(compared_to_national) as compared_to_national,
        CASE 
            WHEN score = 'Not Available' THEN NULL
            ELSE TRY_CAST(score as DECIMAL(10,4))
        END as score,
        _ingestion_timestamp,
        _row_hash,
        CURRENT_TIMESTAMP as _processed_timestamp
    FROM source
    WHERE facility_id IS NOT NULL
      AND measure_id IS NOT NULL
      AND period_start_date IS NOT NULL
),

categorized AS (
    SELECT
        *,
        CASE
            WHEN measure_id LIKE '%CLABSI%' THEN 'Central Line Associated BSI'
            WHEN measure_id LIKE '%CAUTI%' THEN 'Catheter Associated UTI'
            WHEN measure_id LIKE '%SSI%' THEN 'Surgical Site Infection'
            WHEN measure_id LIKE '%CDI%' THEN 'C. difficile Infection'
            WHEN measure_id LIKE '%MRSA%' THEN 'MRSA Bacteremia'
            ELSE 'Other'
        END as infection_category
    FROM cleaned
)

SELECT * FROM categorized