WITH disclosure_counts AS (
    SELECT
        person_id,
        COUNT(*) AS disclosure_count
    FROM {{ ref('stg_disclosures') }}
    WHERE has_disclosure
    GROUP BY person_id
),

minister_counts AS (
    SELECT
        person_id,
        COUNT(*) AS minister_role_count
    FROM {{ ref('stg_ministers') }}
    GROUP BY person_id
),

current_committee_counts AS (
    SELECT
        person_id,
        COUNT(DISTINCT committee_name) AS current_committee_count
    FROM {{ ref('stg_committees') }}
    WHERE is_current AND is_committee
    GROUP BY person_id
),

highest_education AS (
    SELECT
        person_id,
        MAX(education_rank) AS highest_education_rank
    FROM {{ ref('stg_education') }}
    GROUP BY person_id
),

term_spans AS (
    SELECT
        person_id,
        MIN(start_year) AS first_term_year,
        MAX(COALESCE(end_year, 2026)) AS last_term_year
    FROM {{ ref('stg_terms') }}
    GROUP BY person_id
)

SELECT
    m.person_id,
    m.first_name,
    m.last_name,
    m.full_name,
    m.party,
    m.constituency,
    m.is_active,
    m.birth_year,
    m.gender,
    m.profession,
    m.birth_place,
    t.first_term_year,
    t.last_term_year,
    (t.first_term_year // 10) * 10 AS first_term_decade,
    COALESCE(e.highest_education_rank, 0) AS highest_education_rank,
    CASE COALESCE(e.highest_education_rank, 0)
        WHEN 5 THEN 'Tohtori / Lisensiaatti'
        WHEN 4 THEN 'Ylempi korkeakoulu'
        WHEN 3 THEN 'Alempi korkeakoulu / Opistoaste'
        WHEN 2 THEN 'Toinen aste / Lukio / Ammatillinen'
        WHEN 1 THEN 'Perusaste / Kansakoulu'
        ELSE 'Ei tietoa / Muu'
    END AS highest_education_level,
    COALESCE(e.highest_education_rank, 0) >= 3 AS has_higher_education,
    COALESCE(e.highest_education_rank, 0) >= 4 AS has_masters_or_higher,
    COALESCE(d.disclosure_count, 0) AS disclosure_count,
    COALESCE(mn.minister_role_count, 0) AS minister_role_count,
    COALESCE(mn.minister_role_count, 0) > 0 AS is_minister,
    COALESCE(c.current_committee_count, 0) AS current_committee_count
FROM {{ ref('stg_mps') }} AS m
LEFT JOIN disclosure_counts AS d
    ON m.person_id = d.person_id
LEFT JOIN minister_counts AS mn
    ON m.person_id = mn.person_id
LEFT JOIN current_committee_counts AS c
    ON m.person_id = c.person_id
LEFT JOIN highest_education AS e
    ON m.person_id = e.person_id
LEFT JOIN term_spans AS t
    ON m.person_id = t.person_id
