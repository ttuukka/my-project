WITH decades AS (
    SELECT UNNEST(RANGE(1900, 2030, 10)) AS decade
),

mp_decades AS (
    SELECT DISTINCT
        t.person_id,
        d.decade
    FROM {{ ref('stg_terms') }} AS t
    INNER JOIN decades AS d
        ON t.start_year <= d.decade + 9
       AND COALESCE(t.end_year, 2026) >= d.decade
)

SELECT
    md.decade,
    m.party,
    COUNT(DISTINCT m.person_id) AS mp_count,
    ROUND(AVG(CASE WHEN m.highest_education_rank > 0 THEN m.highest_education_rank END), 2) AS avg_education_rank,
    ROUND(100.0 * AVG(CASE WHEN m.has_higher_education THEN 1.0 ELSE 0.0 END), 1) AS higher_ed_pct,
    ROUND(100.0 * AVG(CASE WHEN m.has_masters_or_higher THEN 1.0 ELSE 0.0 END), 1) AS masters_or_higher_pct
FROM mp_decades AS md
INNER JOIN {{ ref('dim_mps') }} AS m
    ON md.person_id = m.person_id
GROUP BY md.decade, m.party
ORDER BY md.decade ASC, mp_count DESC
