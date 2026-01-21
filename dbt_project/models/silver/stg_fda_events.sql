/*
Staging model for FDA adverse events
Cleans and standardizes adverse drug event reports
*/

WITH source AS (
    SELECT * FROM "mediquality"."main_bronze"."bronze_fda_events"
),

cleaned AS (
    SELECT
        -- Event identifiers
        TRIM(safetyreportid) as event_id,
        drug_sequence,
        
        -- Dates
        TRY_CAST(
            STRPTIME(receivedate, '%Y%m%d')
            as DATE
        ) as receive_date,
        TRY_CAST(
            STRPTIME(receiptdate, '%Y%m%d')
            as DATE
        ) as receipt_date,
        
        -- Severity flags
        CASE WHEN serious = '1' THEN TRUE ELSE FALSE END as is_serious,
        CASE WHEN seriousnessdeath = '1' THEN TRUE ELSE FALSE END as resulted_in_death,
        CASE WHEN seriousnesslifethreatening = '1' THEN TRUE ELSE FALSE END as was_life_threatening,
        CASE WHEN seriousnesshospitalization = '1' THEN TRUE ELSE FALSE END as required_hospitalization,
        
        -- Patient demographics - FIXED AGE UNITS
        TRY_CAST(patient_age as DECIMAL(10,2)) as patient_age,
        CASE patient_age_unit
            WHEN '800' THEN 'Decade'
            WHEN '801' THEN 'Year'
            WHEN '802' THEN 'Month'
            WHEN '803' THEN 'Week'
            WHEN '804' THEN 'Day'
            WHEN '805' THEN 'Hour'
            ELSE NULL
        END as patient_age_unit,
        
        CASE patient_sex
            WHEN '1' THEN 'Male'
            WHEN '2' THEN 'Female'
            ELSE 'Unknown'
        END as patient_sex,
        
        TRY_CAST(patient_weight as DECIMAL(10,2)) as patient_weight_kg,
        
        -- Drug information
        TRIM(UPPER(drug_name)) as drug_name,
        TRIM(drug_indication) as drug_indication,
        CASE drug_characterization
            WHEN '1' THEN 'Suspect'
            WHEN '2' THEN 'Concomitant'
            WHEN '3' THEN 'Interacting'
            ELSE NULL
        END as drug_role,
        
        -- Reactions
        reactions,
        
        -- Metadata
        _ingestion_timestamp,
        _row_hash,
        CURRENT_TIMESTAMP as _processed_timestamp
        
    FROM source
    
    WHERE safetyreportid IS NOT NULL
      AND drug_name IS NOT NULL
),

-- Normalize age to years for consistency - FIXED CONVERSION
age_normalized AS (
    SELECT
        *,
        CASE patient_age_unit
            WHEN 'Decade' THEN patient_age * 10.0
            WHEN 'Year' THEN patient_age
            WHEN 'Month' THEN patient_age / 12.0
            WHEN 'Week' THEN patient_age / 52.0
            WHEN 'Day' THEN patient_age / 365.0
            WHEN 'Hour' THEN patient_age / 8760.0
            ELSE NULL
        END as patient_age_years
    FROM cleaned
)

SELECT * FROM age_normalized
