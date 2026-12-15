SELECT
    person_id,
    first_name,
    last_name,
    first_name || ' ' || last_name AS full_name,
    party,
    constituency,
    is_active,
    CAST(birth_year AS INTEGER) AS birth_year,
    gender,
    profession,
    birth_place
FROM {{ source('raw', 'mps') }}
