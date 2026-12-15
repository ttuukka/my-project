SELECT
    person_id,
    role,
    cabinet,
    start_date AS start_date_raw,
    end_date AS end_date_raw,
    TRY_STRPTIME(start_date, '%d.%m.%Y')::DATE AS start_date,
    TRY_STRPTIME(end_date, '%d.%m.%Y')::DATE AS end_date,
    COALESCE(
        YEAR(TRY_STRPTIME(start_date, '%d.%m.%Y')),
        TRY_CAST(start_date AS INTEGER)
    ) AS start_year,
    COALESCE(
        YEAR(TRY_STRPTIME(end_date, '%d.%m.%Y')),
        TRY_CAST(end_date AS INTEGER)
    ) AS end_year
FROM {{ source('raw', 'ministers') }}
