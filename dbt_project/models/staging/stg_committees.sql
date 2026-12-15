SELECT
    person_id,
    committee_name,
    committee_code,
    is_committee,
    CASE
        WHEN role IS NULL THEN NULL
        ELSE UPPER(LEFT(role, 1)) || LOWER(SUBSTRING(role, 2))
    END AS role,
    start_date AS start_date_raw,
    end_date AS end_date_raw,
    period,
    TRY_STRPTIME(start_date, '%d.%m.%Y')::DATE AS start_date,
    TRY_STRPTIME(end_date, '%d.%m.%Y')::DATE AS end_date,
    TRY_CAST(REGEXP_EXTRACT(COALESCE(start_date, period), '(\d{4})', 1) AS INTEGER) AS start_year,
    TRY_CAST(REGEXP_EXTRACT(end_date, '(\d{4})', 1) AS INTEGER) AS end_year,
    is_current
FROM {{ source('raw', 'committees') }}
