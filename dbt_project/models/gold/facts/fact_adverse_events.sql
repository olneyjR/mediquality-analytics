{{
  config(
    materialized='incremental',
    unique_key=['event_key'],
    on_schema_change='append_new_columns',
    tags=['gold', 'fact']
  )
}}

/*
Adverse Drug Events Fact Table
Grain: One row per drug per adverse event report
*/

WITH events AS (
    SELECT * FROM {{ ref('stg_fda_events') }}
    {% if is_incremental() %}
    WHERE _processed_timestamp > (SELECT MAX(_loaded_at) FROM {{ this }})
    {% endif %}
),

drug_dim AS (
    SELECT * FROM {{ ref('dim_drug') }}
),

date_dim AS (
    SELECT * FROM {{ ref('dim_date') }}
)

SELECT
    -- Surrogate key
    {{ dbt_utils.generate_surrogate_key(['e.event_id', 'e.drug_sequence']) }} as event_key,
    
    -- Dimension keys
    d_drug.drug_sk as drug_key,
    d_receive.date_sk as receive_date_key,
    d_receipt.date_sk as receipt_date_key,
    
    -- Degenerate dimensions
    e.event_id,
    e.drug_sequence,
    e.patient_sex,
    e.drug_role,
    e.drug_indication,
    
    -- Metrics
    e.patient_age_years,
    e.patient_weight_kg,
    
    -- Severity flags (semi-additive - can count events)
    CAST(e.is_serious AS INTEGER) as serious_event_count,
    CAST(e.resulted_in_death AS INTEGER) as death_count,
    CAST(e.was_life_threatening AS INTEGER) as life_threatening_count,
    CAST(e.required_hospitalization AS INTEGER) as hospitalization_count,
    
    -- Reactions (for text analysis)
    e.reactions,
    
    -- Calculated severity score
    CASE
        WHEN e.resulted_in_death THEN 5
        WHEN e.was_life_threatening THEN 4
        WHEN e.required_hospitalization THEN 3
        WHEN e.is_serious THEN 2
        ELSE 1
    END as severity_score,
    
    -- Audit columns
    e._processed_timestamp as _source_timestamp,
    CURRENT_TIMESTAMP as _loaded_at
    
FROM events e
LEFT JOIN drug_dim d_drug 
    ON e.drug_name = d_drug.drug_name
LEFT JOIN date_dim d_receive 
    ON e.receive_date = d_receive.date_day
LEFT JOIN date_dim d_receipt 
    ON e.receipt_date = d_receipt.date_day