{{
  config(
    materialized='incremental',
    unique_key='hospital_sk',
    tags=['gold', 'dimension']
  )
}}

WITH source AS (
    SELECT * FROM {{ ref('stg_cms_hospitals') }}
)

{% if is_incremental() %}

, existing AS (
    SELECT *
    FROM {{ this }}
    WHERE is_current = TRUE
)

, changes AS (
    SELECT
        s.hospital_id,
        s._row_hash,
        s._processed_timestamp,
        CASE
            WHEN e.hospital_id IS NULL THEN 'INSERT'
            WHEN s._row_hash != e._row_hash THEN 'UPDATE'
            ELSE 'NO_CHANGE'
        END as change_type
    FROM source s
    LEFT JOIN existing e ON s.hospital_id = e.hospital_id
)

{% endif %}

SELECT
    {{ dbt_utils.generate_surrogate_key(['hospital_id', '_processed_timestamp']) }} as hospital_sk,
    hospital_id,
    hospital_name,
    address,
    city,
    state,
    zip_code,
    county,
    phone_number,
    hospital_type,
    ownership_type,
    has_emergency_services,
    overall_rating,
    _processed_timestamp as valid_from,
    CAST('9999-12-31' AS TIMESTAMP) as valid_to,
    TRUE as is_current
FROM source
