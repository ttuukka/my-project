WITH classified AS (
    SELECT
        person_id,
        degree,
        school,
        year AS year_raw,
        TRY_CAST(REGEXP_EXTRACT(CAST(year AS VARCHAR), '(\d{4})', 1) AS INTEGER) AS graduation_year,
        CASE
            WHEN degree IS NULL THEN 0
            WHEN LOWER(degree) LIKE '%tohtori%'
              OR (LOWER(degree) LIKE '%lisensiaatti%' AND LOWER(degree) NOT LIKE '%lääketieteen%')
                THEN 5
            WHEN LOWER(degree) LIKE '%maisteri%'
              OR LOWER(degree) LIKE '%diplomi-insinööri%'
              OR LOWER(degree) LIKE '%varatuomari%'
              OR LOWER(degree) LIKE '%oikeustieteen kand%'
              OR LOWER(degree) LIKE '%lakitieteen kand%'
              OR LOWER(degree) LIKE '%ylempi oikeustutkinto%'
              OR LOWER(degree) LIKE '%lääketieteen lisensiaatti%'
              OR LOWER(degree) LIKE '%hammaslääketieteen%'
              OR LOWER(degree) LIKE '%eläinlääketieteen%'
              OR LOWER(degree) LIKE '%agronomi%'
              OR LOWER(degree) LIKE '%ekonomi%'
              OR LOWER(degree) LIKE '%arkkitehti%'
              OR LOWER(degree) LIKE '%proviisori%'
              OR LOWER(degree) LIKE '%filosofian kand%'
              OR LOWER(degree) LIKE '%valtiotieteiden kand%'
              OR LOWER(degree) LIKE '%yhteiskuntatieteiden kand%'
              OR LOWER(degree) LIKE '%teologian kand%'
              OR LOWER(degree) LIKE '%teologian erotutkinto%'
              OR LOWER(degree) LIKE '%pappisvihkimys%'
              OR LOWER(degree) LIKE '%pastoraalitutkinto%'
              OR LOWER(degree) LIKE '%ylempi amk%'
              OR LOWER(degree) LIKE '%yamk%'
              OR LOWER(degree) LIKE '%mba%'
              OR LOWER(degree) LIKE '%master%'
              OR LOWER(degree) LIKE '%korkeakoulututkinto%'
                THEN 4
            WHEN LOWER(degree) LIKE '%amk%'
              OR LOWER(degree) LIKE '%tradenomi%'
              OR LOWER(degree) LIKE '%insinööri%'
              OR LOWER(degree) LIKE '%sairaanhoitaja%'
              OR LOWER(degree) LIKE '%sosionomi%'
              OR LOWER(degree) LIKE '%kandidaatti%'
              OR LOWER(degree) LIKE '%kansakoulunopettaja%'
              OR LOWER(degree) LIKE '%seminaari%'
              OR LOWER(degree) LIKE '%opisto%'
              OR LOWER(degree) LIKE '%merkonomi%'
              OR LOWER(degree) LIKE '%agrologi%'
              OR LOWER(degree) LIKE '%hortonomi%'
              OR LOWER(degree) LIKE '%bachelor%'
              OR LOWER(degree) LIKE '%upseeri%'
              OR LOWER(degree) LIKE '%kadetti%'
                THEN 3
            WHEN LOWER(degree) LIKE '%ylioppilas%'
              OR LOWER(degree) LIKE '%lukio%'
              OR LOWER(degree) LIKE '%ammattikoulu%'
              OR LOWER(degree) LIKE '%ammatti%'
              OR LOWER(degree) LIKE '%maamieskoulu%'
              OR LOWER(degree) LIKE '%kauppakoulu%'
              OR LOWER(degree) LIKE '%kansanopisto%'
              OR LOWER(degree) LIKE '%työväen akatemia%'
              OR LOWER(degree) LIKE '%poliisikoulu%'
              OR LOWER(degree) LIKE '%talouskoulu%'
              OR LOWER(degree) LIKE '%emäntäkoulu%'
              OR LOWER(degree) LIKE '%tutkinto%'
                THEN 2
            WHEN LOWER(degree) LIKE '%kansakoulu%'
              OR LOWER(degree) LIKE '%keskikoulu%'
              OR LOWER(degree) LIKE '%peruskoulu%'
              OR LOWER(degree) LIKE '%oppikoulu%'
                THEN 1
            ELSE 0
        END AS education_rank
    FROM {{ source('raw', 'education') }}
)

SELECT
    person_id,
    degree,
    school,
    year_raw,
    graduation_year,
    education_rank,
    CASE education_rank
        WHEN 5 THEN 'Tohtori / Lisensiaatti'
        WHEN 4 THEN 'Ylempi korkeakoulu'
        WHEN 3 THEN 'Alempi korkeakoulu / Opistoaste'
        WHEN 2 THEN 'Toinen aste / Lukio / Ammatillinen'
        WHEN 1 THEN 'Perusaste / Kansakoulu'
        ELSE 'Muu / Ei luokiteltu'
    END AS education_level,
    education_rank >= 3 AS is_higher_education,
    education_rank >= 4 AS is_masters_or_higher
FROM classified
