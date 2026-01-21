{{
  config(
    materialized='incremental',
    unique_key=['hospital_key', 'measure_key', 'period_start_key'],
    on_schema_change='append_new_columns',
    tags=['gold', 'fact']
  )
}}

/*
Hospital Quality Metrics Fact Table
Grain: One row per hospital per measure per time period
*/

WITH infections AS (
    SELECT * FROM {{ ref('stg_cms_infections') }}
    {% if is_incremental() %}
    WHERE _processed_timestamp > (SELECT MAX(_loaded_at) FROM {{ this }})
    {% endif %}
),

hospital_dim AS (
    SELECT * FROM {{ ref('dim_hospital') }}
    WHERE is_current = TRUE
),

date_dim AS (
    SELECT * FROM {{ ref('dim_date') }}
)

SELECT
    -- Dimension keys
    h.hospital_sk as hospital_key,
    {{ dbt_utils.generate_surrogate_key(['i.measure_id']) }} as measure_key,
    d_start.date_sk as period_start_key,
    d_end.date_sk as period_end_key,
    
    -- Degenerate dimensions (attributes of the fact)
    i.measure_id,
    i.measure_name,
    i.infection_category,
    i.compared_to_national,
    
    -- Metrics
    i.score as sir_score,  -- Standardized Infection Ratio
--     i.predicted_cases,
--     i.device_days,
    
    -- Derived metrics
    CASE
        WHEN i.compared_to_national = 'Better than the National Benchmark' THEN 1
        WHEN i.compared_to_national = 'No Different than the National Benchmark' THEN 0
        WHEN i.compared_to_national = 'Worse than the National Benchmark' THEN -1
        ELSE NULL
    END as performance_flag,
    
    -- Audit columns
    i._processed_timestamp as _source_timestamp,
    CURRENT_TIMESTAMP as _loaded_at
    
FROM infections i
INNER JOIN hospital_dim h 
    ON i.hospital_id = h.hospital_id
LEFT JOIN date_dim d_start 
    ON i.period_start_date = d_start.date_day
LEFT JOIN date_dim d_end 
    ON i.period_end_date = d_end.date_day