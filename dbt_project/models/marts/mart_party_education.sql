WITH all_time AS (
    SELECT
        'Kaikki (1907–)' AS scope,
        party,
        COUNT(*) AS mp_count,
        ROUND(AVG(CASE WHEN highest_education_rank > 0 THEN highest_education_rank END), 2) AS avg_education_rank,
        ROUND(100.0 * AVG(CASE WHEN has_higher_education THEN 1.0 ELSE 0.0 END), 1) AS higher_ed_pct,
        ROUND(100.0 * AVG(CASE WHEN has_masters_or_higher THEN 1.0 ELSE 0.0 END), 1) AS masters_or_higher_pct
    FROM {{ ref('dim_mps') }}
    GROUP BY party
),

current_only AS (
    SELECT
        'Nykyiset' AS scope,
        party,
        COUNT(*) AS mp_count,
        ROUND(AVG(CASE WHEN highest_education_rank > 0 THEN highest_education_rank END), 2) AS avg_education_rank,
        ROUND(100.0 * AVG(CASE WHEN has_higher_education THEN 1.0 ELSE 0.0 END), 1) AS higher_ed_pct,
        ROUND(100.0 * AVG(CASE WHEN has_masters_or_higher THEN 1.0 ELSE 0.0 END), 1) AS masters_or_higher_pct
    FROM {{ ref('dim_mps') }}
    WHERE is_active
    GROUP BY party
)

SELECT * FROM all_time
UNION ALL
SELECT * FROM current_only
ORDER BY scope, masters_or_higher_pct DESC, mp_count DESC
