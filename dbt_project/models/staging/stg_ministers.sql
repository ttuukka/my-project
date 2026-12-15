SELECT
    person_id,
    role,
    cabinet,
    CAST(start_date AS VARCHAR) AS start_date_raw,
    CAST(end_date AS VARCHAR) AS end_date_raw,
    COALESCE(
        TRY_CAST(start_date AS DATE),
        TRY_STRPTIME(CAST(start_date AS VARCHAR), '%d.%m.%Y')::DATE
    ) AS start_date,
    COALESCE(
        TRY_CAST(end_date AS DATE),
        TRY_STRPTIME(CAST(end_date AS VARCHAR), '%d.%m.%Y')::DATE
    ) AS end_date,
    COALESCE(
        YEAR(COALESCE(TRY_CAST(start_date AS DATE), TRY_STRPTIME(CAST(start_date AS VARCHAR), '%d.%m.%Y')::DATE)),
        TRY_CAST(CAST(start_date AS VARCHAR) AS INTEGER)
    ) AS start_year,
    COALESCE(
        YEAR(COALESCE(TRY_CAST(end_date AS DATE), TRY_STRPTIME(CAST(end_date AS VARCHAR), '%d.%m.%Y')::DATE)),
        TRY_CAST(CAST(end_date AS VARCHAR) AS INTEGER)
    ) AS end_year
FROM {{ source('raw', 'ministers') }}
