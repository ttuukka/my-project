SELECT
    e.person_id,
    m.full_name,
    m.party,
    m.constituency,
    m.is_active,
    m.first_term_year,
    m.first_term_decade,
    m.is_minister,
    m.minister_role_count,
    e.degree,
    e.school,
    e.graduation_year,
    e.education_rank,
    e.education_level,
    e.is_higher_education,
    e.is_masters_or_higher
FROM {{ ref('stg_education') }} AS e
INNER JOIN {{ ref('dim_mps') }} AS m
    ON e.person_id = m.person_id
