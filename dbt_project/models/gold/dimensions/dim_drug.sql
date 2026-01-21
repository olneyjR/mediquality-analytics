{{
  config(
    materialized='table',
    tags=['gold', 'dimension']
  )
}}

/*
Drug Dimension
Unique list of drugs from FDA adverse events
*/

WITH drug_events AS (
    SELECT DISTINCT
        drug_name,
        drug_indication
    FROM {{ ref('stg_fda_events') }}
    WHERE drug_name IS NOT NULL
),

-- Aggregate indications per drug
drug_aggregated AS (
    SELECT
        drug_name,
        STRING_AGG(drug_indication, ' | ') 
             as common_indications
    FROM drug_events
    WHERE drug_indication IS NOT NULL
    GROUP BY drug_name
)

SELECT
    {{ dbt_utils.generate_surrogate_key(['drug_name']) }} as drug_sk,
    drug_name,
    common_indications,
    CURRENT_TIMESTAMP as created_at
FROM drug_aggregated