{{
  config(
    materialized='view',
    tags=['bronze', 'cms']
  )
}}

/*
Bronze layer view for CMS Healthcare Associated Infections
*/

SELECT
    *,
    {{ dbt_utils.generate_surrogate_key([
        'facility_id',
        'measure_id',
        'start_date',
        'end_date'
    ]) }} as _row_hash

FROM read_parquet('/opt/airflow/lakehouse/bronze/cms_infections/*/data.parquet', union_by_name=true)

WHERE facility_id IS NOT NULL
  AND measure_id IS NOT NULL