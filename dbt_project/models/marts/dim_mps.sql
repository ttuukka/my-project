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
    COALESCE(d.disclosure_count, 0) AS disclosure_count,
    COALESCE(mn.minister_role_count, 0) AS minister_role_count,
    COALESCE(c.current_committee_count, 0) AS current_committee_count
FROM {{ ref('stg_mps') }} AS m
LEFT JOIN disclosure_counts AS d
    ON m.person_id = d.person_id
LEFT JOIN minister_counts AS mn
    ON m.person_id = mn.person_id
LEFT JOIN current_committee_counts AS c
    ON m.person_id = c.person_id
