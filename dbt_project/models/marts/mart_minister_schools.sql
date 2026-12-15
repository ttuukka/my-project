SELECT
    school,
    COUNT(DISTINCT CASE WHEN is_minister THEN person_id END) AS minister_count,
    COUNT(DISTINCT person_id) AS total_mp_count,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN is_minister THEN person_id END)
        / NULLIF(COUNT(DISTINCT person_id), 0),
        1
    ) AS minister_share_pct
FROM {{ ref('fct_education') }}
WHERE school IS NOT NULL
GROUP BY school
ORDER BY minister_count DESC, total_mp_count DESC
