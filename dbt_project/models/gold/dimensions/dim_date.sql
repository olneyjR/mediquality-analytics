{{
  config(
    materialized='table',
    tags=['gold', 'dimension']
  )
}}

/*
Date Dimension
Standard date dimension for time-based analysis
*/

WITH date_spine AS (
    {{ dbt_utils.date_spine(
        datepart="day",
        start_date="cast('2020-01-01' as date)",
        end_date="cast('2030-12-31' as date)"
    ) }}
),

date_attributes AS (
    SELECT
        date_day,
        {{ dbt_utils.generate_surrogate_key(['date_day']) }} as date_sk,
        
        -- Date parts
        YEAR(date_day) as year,
        QUARTER(date_day) as quarter,
        MONTH(date_day) as month,
        WEEK(date_day) as week_of_year,
        DAY(date_day) as day_of_month,
        DAYOFWEEK(date_day) as day_of_week,
        DAYOFYEAR(date_day) as day_of_year,
        
        -- Formatted strings
        STRFTIME(date_day, '%Y-%m') as year_month,
        CONCAT(CAST(YEAR(date_day) AS VARCHAR), '-Q', CAST(QUARTER(date_day) AS VARCHAR)) as year_quarter,
        STRFTIME(date_day, '%A') as day_name,
        STRFTIME(date_day, '%B') as month_name,
        
        -- Flags
        CASE WHEN DAYOFWEEK(date_day) IN (6, 7) THEN TRUE ELSE FALSE END as is_weekend,
        CASE WHEN MONTH(date_day) IN (1,2,3) THEN 'Q1'
             WHEN MONTH(date_day) IN (4,5,6) THEN 'Q2'
             WHEN MONTH(date_day) IN (7,8,9) THEN 'Q3'
             ELSE 'Q4'
        END as quarter_name
        
    FROM date_spine
)

SELECT * FROM date_attributes