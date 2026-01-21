{{
  config(
    materialized='table',
    tags=['silver', 'cms', 'staging']
  )
}}

WITH source AS (
    SELECT * FROM {{ ref('bronze_cms_hospitals') }}
),

cleaned AS (
    SELECT
        TRIM(facility_id) as hospital_id,
        TRIM(facility_name) as hospital_name,
        TRIM(address) as address,
        TRIM(citytown) as city,
        UPPER(TRIM(state)) as state,
        TRIM(zip_code) as zip_code,
        TRIM(countyparish) as county,
        TRIM(telephone_number) as phone_number,
        TRIM(hospital_type) as hospital_type,
        TRIM(hospital_ownership) as ownership_type,
        CASE
            WHEN emergency_services = 'Yes' THEN TRUE
            WHEN emergency_services = 'No' THEN FALSE
            ELSE NULL
        END as has_emergency_services,
        TRY_CAST(hospital_overall_rating as INTEGER) as overall_rating,
        _ingestion_timestamp,
        _row_hash,
        CURRENT_TIMESTAMP as _processed_timestamp
    FROM source
    WHERE facility_id IS NOT NULL
      AND facility_name IS NOT NULL
      AND state IS NOT NULL
),

deduped AS (
    SELECT *
    FROM (
        SELECT
            *,
            ROW_NUMBER() OVER (
                PARTITION BY hospital_id
                ORDER BY _ingestion_timestamp DESC
            ) as rn
        FROM cleaned
    ) ranked
    WHERE rn = 1
)

SELECT * EXCLUDE (rn) FROM deduped