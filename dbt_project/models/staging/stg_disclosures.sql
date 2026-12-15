SELECT
    person_id,
    category AS raw_category,
    CASE
        WHEN category LIKE 'Hallinto- ja luottamustehtävät%' THEN 'Hallinto- ja luottamustehtävät'
        WHEN category LIKE 'Liike- tai sijoitustoimintaa varten hankitut%' THEN 'Sijoitukset ja omistukset'
        WHEN category LIKE 'Liike- tai sijoitustoimintaa varten otetut%' THEN 'Velat ja takaukset'
        WHEN category LIKE 'Palkatut toimet%' THEN 'Palkatut yksityiset toimet'
        WHEN category LIKE 'Ammatin ja elinkeinon%' THEN 'Ammatin ja elinkeinon harjoittaminen'
        WHEN category LIKE 'Valtion, kunnan%' THEN 'Julkisyhteisöjen virat'
        WHEN category LIKE 'Lahjailmoitu%' THEN 'Lahjailmoitukset'
        WHEN category LIKE 'Tuloilmoitus%' OR category LIKE '%tulot%' THEN 'Tulot ja tuloilmoitukset'
        ELSE 'Muut sidonnaisuudet'
    END AS category_group,
    title,
    CASE
        WHEN detail LIKE 'Ei ilmoitettavia%' THEN NULL
        ELSE detail
    END AS disclosure_detail,
    detail NOT LIKE 'Ei ilmoitettavia%' AS has_disclosure
FROM {{ source('raw', 'disclosures') }}
