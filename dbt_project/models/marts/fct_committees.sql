SELECT
    c.person_id,
    m.full_name,
    m.party,
    m.constituency,
    c.committee_name,
    c.committee_code,
    c.is_committee,
    c.role,
    c.start_date,
    c.end_date,
    c.start_year,
    c.end_year,
    c.is_current
FROM {{ ref('stg_committees') }} AS c
INNER JOIN {{ ref('stg_mps') }} AS m
    ON c.person_id = m.person_id
