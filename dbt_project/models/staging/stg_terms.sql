WITH parsed AS (
    SELECT
        person_id,
        CAST(start_date AS VARCHAR) AS start_date_raw,
        CAST(end_date AS VARCHAR) AS end_date_raw,
        COALESCE(
            TRY_CAST(start_date AS DATE),
            TRY_STRPTIME(CAST(start_date AS VARCHAR), '%d.%m.%Y')::DATE
        ) AS start_date,
        COALESCE(
            TRY_CAST(end_date AS DATE),
            TRY_STRPTIME(CAST(end_date AS VARCHAR), '%d.%m.%Y')::DATE
        ) AS end_date
    FROM {{ source('raw', 'terms') }}
)

SELECT
    person_id,
    start_date_raw,
    end_date_raw,
    start_date,
    end_date,
    YEAR(start_date) AS start_year,
    YEAR(end_date) AS end_year
FROM parsed
