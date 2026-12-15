SELECT
    party,
    COUNT(*) AS active_mps,
    SUM(disclosure_count) AS total_disclosures,
    ROUND(AVG(disclosure_count), 2) AS avg_disclosures_per_mp,
    SUM(CASE WHEN disclosure_count > 0 THEN 1 ELSE 0 END) AS mps_with_disclosures
FROM {{ ref('dim_mps') }}
WHERE is_active
GROUP BY party
ORDER BY avg_disclosures_per_mp DESC
