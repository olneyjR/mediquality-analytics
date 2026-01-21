{{
  config(
    materialized='table',
    tags=['gold', 'mart', 'reporting']
  )
}}

/*
Hospital Safety Scorecard Mart
Business-friendly view of hospital infection performance
*/

WITH latest_period AS (
    SELECT 
        hospital_key,
        MAX(period_start_key) as latest_period_start
    FROM {{ ref('fact_hospital_quality') }}
    GROUP BY hospital_key
),

current_metrics AS (
    SELECT
        f.hospital_key,
        f.infection_category,
        AVG(f.sir_score) as avg_sir,
        SUM(f.performance_flag) as net_performance_score,
        COUNT(*) as measure_count
    FROM {{ ref('fact_hospital_quality') }} f
    INNER JOIN latest_period lp 
        ON f.hospital_key = lp.hospital_key
        AND f.period_start_key = lp.latest_period_start
    GROUP BY f.hospital_key, f.infection_category
),

hospital_summary AS (
    SELECT
        h.hospital_id,
        h.hospital_name,
        h.city,
        h.state,
        h.hospital_type,
        h.ownership_type,
        h.overall_rating,
        
        -- CLABSI metrics
        MAX(CASE WHEN m.infection_category = 'Central Line Associated BSI' 
            THEN m.avg_sir END) as clabsi_sir,
        MAX(CASE WHEN m.infection_category = 'Central Line Associated BSI' 
            THEN m.net_performance_score END) as clabsi_performance,
            
        -- CAUTI metrics
        MAX(CASE WHEN m.infection_category = 'Catheter Associated UTI' 
            THEN m.avg_sir END) as cauti_sir,
        MAX(CASE WHEN m.infection_category = 'Catheter Associated UTI' 
            THEN m.net_performance_score END) as cauti_performance,
            
        -- SSI metrics
        MAX(CASE WHEN m.infection_category = 'Surgical Site Infection' 
            THEN m.avg_sir END) as ssi_sir,
        MAX(CASE WHEN m.infection_category = 'Surgical Site Infection' 
            THEN m.net_performance_score END) as ssi_performance,
            
        -- Overall safety score (lower SIR is better)
        AVG(m.avg_sir) as overall_safety_score,
        SUM(m.net_performance_score) as total_performance_score
        
    FROM {{ ref('dim_hospital') }} h
    LEFT JOIN current_metrics m 
        ON h.hospital_sk = m.hospital_key
    WHERE h.is_current = TRUE
    GROUP BY 
        h.hospital_id,
        h.hospital_name,
        h.city,
        h.state,
        h.hospital_type,
        h.ownership_type,
        h.overall_rating
)

SELECT
    *,
    -- Risk categorization
    CASE
        WHEN overall_safety_score < 0.5 THEN 'Excellent'
        WHEN overall_safety_score < 0.75 THEN 'Good'
        WHEN overall_safety_score < 1.0 THEN 'Average'
        WHEN overall_safety_score < 1.5 THEN 'Needs Improvement'
        ELSE 'High Risk'
    END as safety_rating,
    
    CURRENT_TIMESTAMP as report_generated_at
    
FROM hospital_summary
ORDER BY overall_safety_score ASC