# Data Dictionary

## Gold Layer Tables

### dim_hospital

Hospital dimension with slowly changing dimension (SCD) Type 2 tracking.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| hospital_sk | VARCHAR | Surrogate key (hash of hospital_id + timestamp) | `abc123...` |
| hospital_id | VARCHAR | CMS Certification Number (CCN) - Business key | `050001` |
| hospital_name | VARCHAR | Official hospital name | `Mayo Clinic Hospital` |
| address | VARCHAR | Street address | `5777 E Mayo Blvd` |
| city | VARCHAR | City name | `Phoenix` |
| state | VARCHAR | 2-letter state code | `AZ` |
| zip_code | VARCHAR | ZIP code | `85054` |
| county | VARCHAR | County name | `Maricopa` |
| phone_number | VARCHAR | Contact phone | `(480) 555-1234` |
| hospital_type | VARCHAR | Hospital classification | `Acute Care Hospital` |
| ownership_type | VARCHAR | Ownership category | `Voluntary non-profit - Private` |
| has_emergency_services | BOOLEAN | Emergency department flag | `TRUE` |
| overall_rating | INTEGER | CMS star rating (1-5, higher is better) | `4` |
| valid_from | TIMESTAMP | SCD Type 2 start date | `2024-01-20 10:30:00` |
| valid_to | TIMESTAMP | SCD Type 2 end date | `9999-12-31 23:59:59` |
| is_current | BOOLEAN | Current version flag | `TRUE` |
| _row_hash | VARCHAR | Change detection hash | `xyz789...` |

**Grain**: One row per hospital per version (SCD Type 2)

**Primary Key**: `hospital_sk`

**Business Key**: `hospital_id`

---

### dim_drug

Drug dimension from FDA adverse event data.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| drug_sk | VARCHAR | Surrogate key (hash of drug_name) | `def456...` |
| drug_name | VARCHAR | Drug/product name (uppercase) | `ASPIRIN` |
| common_indications | VARCHAR | Pipe-delimited list of common uses | `PAIN \| FEVER \| INFLAMMATION` |
| created_at | TIMESTAMP | Record creation timestamp | `2024-01-20 10:30:00` |

**Grain**: One row per unique drug

**Primary Key**: `drug_sk`

**Business Key**: `drug_name`

---

### dim_date

Standard date dimension for time-based analysis.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| date_sk | VARCHAR | Surrogate key (hash of date_day) | `ghi789...` |
| date_day | DATE | Calendar date | `2024-01-20` |
| year | INTEGER | Year | `2024` |
| quarter | INTEGER | Quarter (1-4) | `1` |
| month | INTEGER | Month (1-12) | `1` |
| week_of_year | INTEGER | ISO week number | `3` |
| day_of_month | INTEGER | Day of month (1-31) | `20` |
| day_of_week | INTEGER | Day of week (1=Monday, 7=Sunday) | `6` |
| day_of_year | INTEGER | Day of year (1-366) | `20` |
| year_month | VARCHAR | YYYY-MM format | `2024-01` |
| year_quarter | VARCHAR | YYYY-QN format | `2024-Q1` |
| day_name | VARCHAR | Day name | `Saturday` |
| month_name | VARCHAR | Month name | `January` |
| is_weekend | BOOLEAN | Weekend flag | `TRUE` |
| quarter_name | VARCHAR | Quarter label | `Q1` |

**Grain**: One row per calendar day

**Primary Key**: `date_sk`

---

### fact_hospital_quality

Hospital infection quality metrics fact table.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| hospital_key | VARCHAR | FK to dim_hospital | `abc123...` |
| measure_key | VARCHAR | Measure identifier hash | `measure_001` |
| period_start_key | VARCHAR | FK to dim_date (period start) | `ghi789...` |
| period_end_key | VARCHAR | FK to dim_date (period end) | `ghi790...` |
| measure_id | VARCHAR | CMS measure identifier | `HAI_1_SIR` |
| measure_name | VARCHAR | Human-readable measure name | `CLABSI SIR` |
| infection_category | VARCHAR | Type of HAI | `Central Line Associated BSI` |
| compared_to_national | VARCHAR | Performance vs benchmark | `Better than the National Benchmark` |
| sir_score | DECIMAL(10,4) | Standardized Infection Ratio (lower is better) | `0.450` |
| predicted_cases | DECIMAL(10,4) | Statistically predicted infections | `12.5` |
| device_days | INTEGER | Device days (denominator) | `1500` |
| performance_flag | INTEGER | -1=Worse, 0=Same, 1=Better | `1` |
| _source_timestamp | TIMESTAMP | Source data timestamp | `2024-01-20 10:00:00` |
| _loaded_at | TIMESTAMP | ETL load timestamp | `2024-01-20 10:30:00` |

**Grain**: One row per hospital per measure per time period

**Primary Key**: `hospital_key`, `measure_key`, `period_start_key`

**SIR Score Interpretation**:
- `< 1.0`: Fewer infections than predicted (better)
- `= 1.0`: As expected
- `> 1.0`: More infections than predicted (worse)

---

### fact_adverse_events

Drug adverse event reports fact table.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| event_key | VARCHAR | Surrogate key (hash of event_id + drug_sequence) | `jkl012...` |
| drug_key | VARCHAR | FK to dim_drug | `def456...` |
| receive_date_key | VARCHAR | FK to dim_date (FDA receive date) | `ghi789...` |
| receipt_date_key | VARCHAR | FK to dim_date (initial receipt) | `ghi788...` |
| event_id | VARCHAR | FDA safety report ID | `12345678` |
| drug_sequence | INTEGER | Drug number in multi-drug report | `1` |
| patient_sex | VARCHAR | Patient sex | `Male` / `Female` / `Unknown` |
| drug_role | VARCHAR | Drug's role in event | `Suspect` / `Concomitant` / `Interacting` |
| drug_indication | VARCHAR | Reason for drug use | `PAIN MANAGEMENT` |
| patient_age_years | DECIMAL(10,2) | Patient age in years | `45.5` |
| patient_weight_kg | DECIMAL(10,2) | Patient weight in kg | `75.0` |
| serious_event_count | INTEGER | 1 if serious, 0 otherwise | `1` |
| death_count | INTEGER | 1 if resulted in death | `0` |
| life_threatening_count | INTEGER | 1 if life-threatening | `0` |
| hospitalization_count | INTEGER | 1 if required hospitalization | `1` |
| reactions | VARCHAR | Pipe-delimited reaction terms | `NAUSEA \| VOMITING \| HEADACHE` |
| severity_score | INTEGER | Calculated severity (1-5, higher is worse) | `3` |
| _source_timestamp | TIMESTAMP | Source data timestamp | `2024-01-15 08:00:00` |
| _loaded_at | TIMESTAMP | ETL load timestamp | `2024-01-20 10:30:00` |

**Grain**: One row per drug per adverse event report

**Primary Key**: `event_key`

**Severity Score**:
- `5`: Death
- `4`: Life-threatening
- `3`: Hospitalization
- `2`: Other serious event
- `1`: Non-serious

---

### mart_hospital_safety_scorecard

Pre-aggregated hospital safety metrics for dashboards.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| hospital_id | VARCHAR | Hospital identifier | `050001` |
| hospital_name | VARCHAR | Hospital name | `Mayo Clinic Hospital` |
| city | VARCHAR | City | `Phoenix` |
| state | VARCHAR | State | `AZ` |
| hospital_type | VARCHAR | Hospital type | `Acute Care Hospital` |
| ownership_type | VARCHAR | Ownership | `Voluntary non-profit - Private` |
| overall_rating | INTEGER | CMS star rating | `4` |
| clabsi_sir | DECIMAL(10,3) | CLABSI infection ratio | `0.450` |
| clabsi_performance | INTEGER | CLABSI performance score | `1` |
| cauti_sir | DECIMAL(10,3) | CAUTI infection ratio | `0.850` |
| cauti_performance | INTEGER | CAUTI performance score | `1` |
| ssi_sir | DECIMAL(10,3) | SSI infection ratio | `1.020` |
| ssi_performance | INTEGER | SSI performance score | `0` |
| overall_safety_score | DECIMAL(10,3) | Average SIR across all infections | `0.773` |
| total_performance_score | INTEGER | Sum of performance flags | `2` |
| safety_rating | VARCHAR | Text rating category | `Good` |
| report_generated_at | TIMESTAMP | Report generation time | `2024-01-20 10:30:00` |

**Grain**: One row per hospital (current version only)

**Safety Rating Categories**:
- `Excellent`: overall_safety_score < 0.5
- `Good`: 0.5 ≤ score < 0.75
- `Average`: 0.75 ≤ score < 1.0
- `Needs Improvement`: 1.0 ≤ score < 1.5
- `High Risk`: score ≥ 1.5

---

### mart_drug_risk_profile

Pre-aggregated drug safety metrics.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| drug_name | VARCHAR | Drug name | `ASPIRIN` |
| common_indications | VARCHAR | Common uses | `PAIN \| FEVER` |
| total_adverse_events | BIGINT | Total event count | `15000` |
| serious_events | BIGINT | Serious event count | `3500` |
| death_reports | BIGINT | Death count | `120` |
| life_threatening_events | BIGINT | Life-threatening count | `250` |
| hospitalization_events | BIGINT | Hospitalization count | `1800` |
| serious_event_rate | DECIMAL(5,2) | % of events that are serious | `23.33` |
| fatality_rate | DECIMAL(5,2) | % of events resulting in death | `0.80` |
| avg_severity_score | DECIMAL(5,2) | Average severity (1-5) | `2.45` |
| avg_patient_age | DECIMAL(5,1) | Average patient age | `58.3` |
| events_last_90_days | BIGINT | Recent event count | `450` |
| risk_classification | VARCHAR | Risk category | `Moderate Risk` |
| report_generated_at | TIMESTAMP | Report generation time | `2024-01-20 10:30:00` |

**Grain**: One row per drug

**Risk Classification**:
- `High Risk`: deaths > 50 OR (events > 100 AND deaths > 10)
- `Moderate Risk`: serious_events > 100 OR avg_severity > 3.5
- `Low Risk`: events > 50
- `Minimal Data`: events ≤ 50

---

## Silver Layer Tables

### stg_cms_hospitals

Cleaned hospital reference data.

**Key Transformations**:
- Trim whitespace from all text fields
- Uppercase state codes
- Parse overall_rating to INTEGER
- Deduplicate on hospital_id (keep most recent)

### stg_cms_infections

Standardized infection metrics.

**Key Transformations**:
- Parse dates to DATE type
- Handle "Not Available" scores → NULL
- Categorize infections by measure_id
- Filter out null facility_id or measure_id

### stg_fda_events

Flattened adverse event reports.

**Key Transformations**:
- Parse YYYYMMDD dates to DATE
- Decode patient_sex codes (1=Male, 2=Female)
- Decode drug_characterization (1=Suspect, 2=Concomitant, 3=Interacting)
- Normalize age to years regardless of original unit
- Uppercase drug names for consistency

---

## Common Queries

### Top 10 Safest Hospitals
```sql
SELECT 
    hospital_name,
    state,
    overall_safety_score,
    safety_rating
FROM gold.mart_hospital_safety_scorecard
WHERE safety_rating IN ('Excellent', 'Good')
ORDER BY overall_safety_score ASC
LIMIT 10;
```

### High-Risk Drugs
```sql
SELECT 
    drug_name,
    total_adverse_events,
    death_reports,
    fatality_rate
FROM gold.mart_drug_risk_profile
WHERE risk_classification = 'High Risk'
ORDER BY death_reports DESC;
```

### Hospital Infection Trends
```sql
SELECT 
    d.year_month,
    AVG(f.sir_score) as avg_sir
FROM gold.fact_hospital_quality f
JOIN gold.dim_date d ON f.period_start_key = d.date_sk
WHERE f.infection_category = 'Central Line Associated BSI'
GROUP BY d.year_month
ORDER BY d.year_month;
```