{{
  config(
    materialized='table',
    tags=['gold', 'mart', 'reporting']
  )
}}

/*
Drug Risk Profile Mart
Aggregate safety metrics per drug
*/

WITH event_summary AS (
    SELECT
        f.drug_key,
        COUNT(DISTINCT f.event_key) as total_events,
        SUM(f.serious_event_count) as serious_events,
        SUM(f.death_count) as deaths,
        SUM(f.life_threatening_count) as life_threatening_events,
        SUM(f.hospitalization_count) as hospitalizations,
        AVG(f.severity_score) as avg_severity_score,
        AVG(f.patient_age_years) as avg_patient_age
    FROM {{ ref('fact_adverse_events') }} f
    GROUP BY f.drug_key
),

-- Recent trends (last 90 days)
recent_trends AS (
    SELECT
        f.drug_key,
        COUNT(DISTINCT f.event_key) as recent_event_count
    FROM {{ ref('fact_adverse_events') }} f
    INNER JOIN {{ ref('dim_date') }} d 
        ON f.receive_date_key = d.date_sk
    WHERE d.date_day >= CURRENT_DATE - INTERVAL '90 days'
    GROUP BY f.drug_key
)

SELECT
    d.drug_name,
    d.common_indications,
    
    -- Event counts
    COALESCE(e.total_events, 0) as total_adverse_events,
    COALESCE(e.serious_events, 0) as serious_events,
    COALESCE(e.deaths, 0) as death_reports,
    COALESCE(e.life_threatening_events, 0) as life_threatening_events,
    COALESCE(e.hospitalizations, 0) as hospitalization_events,
    
    -- Rates
    CASE 
        WHEN e.total_events > 0 
        THEN ROUND(100.0 * e.serious_events / e.total_events, 2)
        ELSE NULL
    END as serious_event_rate,
    
    CASE 
        WHEN e.total_events > 0 
        THEN ROUND(100.0 * e.deaths / e.total_events, 2)
        ELSE NULL
    END as fatality_rate,
    
    -- Average metrics
    ROUND(e.avg_severity_score, 2) as avg_severity_score,
    ROUND(e.avg_patient_age, 1) as avg_patient_age,
    
    -- Trending
    COALESCE(r.recent_event_count, 0) as events_last_90_days,
    
    -- Risk classification
    CASE
        WHEN e.deaths > 50 OR (e.total_events > 100 AND e.deaths > 10) THEN 'High Risk'
        WHEN e.serious_events > 100 OR e.avg_severity_score > 3.5 THEN 'Moderate Risk'
        WHEN e.total_events > 50 THEN 'Low Risk'
        ELSE 'Minimal Data'
    END as risk_classification,
    
    CURRENT_TIMESTAMP as report_generated_at
    
FROM {{ ref('dim_drug') }} d
LEFT JOIN event_summary e ON d.drug_sk = e.drug_key
LEFT JOIN recent_trends r ON d.drug_sk = r.drug_key

-- Only include drugs with at least some adverse event data
WHERE e.total_events > 0

ORDER BY e.total_events DESC