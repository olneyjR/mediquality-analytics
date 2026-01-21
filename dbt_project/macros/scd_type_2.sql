{% macro scd_type_2(
    source_table,
    natural_key,
    attributes,
    valid_from_col='valid_from',
    valid_to_col='valid_to',
    is_current_col='is_current'
) %}

/*
Slowly Changing Dimension Type 2 macro
Tracks historical changes by creating new records with validity dates
*/

WITH source AS (
    SELECT 
        {{ natural_key }},
        {% for attr in attributes %}
        {{ attr }}{% if not loop.last %},{% endif %}
        {% endfor %},
        _processed_timestamp as {{ valid_from_col }}
    FROM {{ source_table }}
),

{% if is_incremental() %}

existing AS (
    SELECT *
    FROM {{ this }}
    WHERE {{ is_current_col }} = TRUE
),
-- Identify changed records
changed AS (
    SELECT 
        s.{{ natural_key }},
        {% for attr in attributes %}
        s.{{ attr }} as new_{{ attr }},
        e.{{ attr }} as old_{{ attr }}{% if not loop.last %},{% endif %}
        {% endfor %}
    FROM source s
    INNER JOIN existing e 
        ON s.{{ natural_key }} = e.{{ natural_key }}
    WHERE 
        {% for attr in attributes %}
        s.{{ attr }} != e.{{ attr }}
        {% if not loop.last %}OR {% endif %}
        {% endfor %}
),

-- Close out old records
updated_existing AS (
    SELECT 
        e.*,
        CASE 
            WHEN c.{{ natural_key }} IS NOT NULL 
            THEN CURRENT_TIMESTAMP
            ELSE e.{{ valid_to_col }}
        END as {{ valid_to_col }},
        CASE 
            WHEN c.{{ natural_key }} IS NOT NULL 
            THEN FALSE
            ELSE e.{{ is_current_col }}
        END as {{ is_current_col }}
    FROM existing e
    LEFT JOIN changed c 
        ON e.{{ natural_key }} = c.{{ natural_key }}
),

-- New and changed records
new_records AS (
    SELECT
        {{ natural_key }},
        {% for attr in attributes %}
        {{ attr }},
        {% endfor %}
        {{ valid_from_col }},
        CAST('9999-12-31' AS TIMESTAMP) as {{ valid_to_col }},
        TRUE as {{ is_current_col }}
    FROM source
    WHERE {{ natural_key }} NOT IN (SELECT {{ natural_key }} FROM existing)
       OR {{ natural_key }} IN (SELECT {{ natural_key }} FROM changed)
)

SELECT * FROM updated_existing
UNION ALL
SELECT * FROM new_records

{% else %}

-- Initial load
SELECT
    {{ natural_key }},
    {% for attr in attributes %}
    {{ attr }},
    {% endfor %}
    {{ valid_from_col }},
    CAST('9999-12-31' AS TIMESTAMP) as {{ valid_to_col }},
    TRUE as {{ is_current_col }}
FROM source

{% endif %}

{% endmacro %}