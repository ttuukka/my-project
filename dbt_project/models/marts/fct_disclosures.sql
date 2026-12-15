SELECT
    d.person_id,
    m.full_name,
    m.party,
    m.is_active,
    d.category_group,
    d.raw_category,
    d.title,
    d.disclosure_detail
FROM {{ ref('stg_disclosures') }} AS d
INNER JOIN {{ ref('stg_mps') }} AS m
    ON d.person_id = m.person_id
WHERE d.has_disclosure
