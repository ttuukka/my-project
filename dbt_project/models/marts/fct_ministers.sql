SELECT
    mn.person_id,
    m.full_name,
    m.party,
    mn.role,
    mn.cabinet,
    mn.start_date,
    mn.end_date,
    mn.start_year,
    mn.end_year
FROM {{ ref('stg_ministers') }} AS mn
INNER JOIN {{ ref('stg_mps') }} AS m
    ON mn.person_id = m.person_id
