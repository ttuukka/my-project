SELECT
    person_id,
    first_name,
    last_name,
    first_name || ' ' || last_name AS full_name,
    party AS raw_party,
    CASE
        -- Major current parties & their historical predecessors / name changes
        WHEN party IN (
            'Keskustan eduskuntaryhmä',
            'Maalaisliiton eduskuntaryhmä'
        ) THEN 'Keskusta'
        WHEN party = 'Kansallisen kokoomuksen eduskuntaryhmä' THEN 'Kokoomus'
        WHEN party = 'Sosialidemokraattinen eduskuntaryhmä' THEN 'SDP'
        WHEN party = 'Ruotsalainen eduskuntaryhmä' THEN 'RKP'
        WHEN party = 'Vihreä eduskuntaryhmä' THEN 'Vihreät'
        WHEN party IN (
            'Vasemmistoliiton eduskuntaryhmä',
            'Suomen kansan demokraattisen liiton eduskuntaryhmä',
            'Demokraattinen vaihtoehto'
        ) THEN 'Vasemmistoliitto'
        WHEN party IN (
            'Perussuomalaisten eduskuntaryhmä',
            'Suomen maaseudun puolueen eduskuntaryhmä'
        ) THEN 'Perussuomalaiset'
        WHEN party IN (
            'Kristillisdemokraattinen eduskuntaryhmä',
            'Kristillisen liiton eduskuntaryhmä'
        ) THEN 'Kristillisdemokraatit'
        WHEN party = 'Liike Nyt -eduskuntaryhmä' THEN 'Liike Nyt'

        -- Historical party name changes / successors
        WHEN party IN (
            'Liberaalisen kansanpuolueen eduskuntaryhmä',
            'Liberaalien eduskuntaryhmä',
            'Suomen kansanpuolue'
        ) THEN 'Liberaalinen kansanpuolue'
        WHEN party IN (
            'Perustuslaillinen oikeistopuolue',
            'Suomen perustuslaillinen kansanpuolue'
        ) THEN 'Perustuslaillinen oikeistopuolue'
        WHEN party IN (
            'Sininen eduskuntaryhmä',
            'Uusi vaihtoehto eduskuntaryhmä'
        ) THEN 'Sininen tulevaisuus'

        -- Smaller / one-person parliamentary groups (strip "eduskuntaryhmä")
        WHEN party = 'Eduskuntaryhmä Timo Vornanen' THEN 'Timo Vornanen'
        WHEN party = 'Eduskuntaryhmä Valta kuuluu kansalle' THEN 'Valta kuuluu kansalle'
        WHEN party = 'Eduskuntaryhmä Immonen' THEN 'Immonen'
        WHEN party = 'Hannu Suhosen eduskuntaryhmä' THEN 'Hannu Suhonen'
        WHEN party = 'Nuorsuomalaisten eduskuntaryhmä' THEN 'Nuorsuomalaiset'
        WHEN party = 'Vasenryhmän eduskuntaryhmä' THEN 'Vasenryhmä'
        WHEN party = 'Tähtiliikkeen eduskuntaryhmä' THEN 'Tähtiliike'
        WHEN party = 'Vaihtoehto Suomelle -eduskuntaryhmä' THEN 'Vaihtoehto Suomelle'
        WHEN party = 'Muutos 2011 eduskuntaryhmä' THEN 'Muutos 2011'
        WHEN party = 'Suomalaisen rintaman eduskuntaryhmä' THEN 'Suomalainen rintama'
        WHEN party = 'Sosialidemokraattinen riippumaton eduskuntaryhmä' THEN 'Sosialidemokraattinen riippumaton'
        WHEN party = 'Sosialistinen eduskuntaryhmä "kuutoset"' THEN 'Sosialistinen ryhmä "kuutoset"'

        -- Fallback: strip any remaining "eduskuntaryhmä" suffix/prefix cleanly
        ELSE TRIM(REGEXP_REPLACE(party, '(?i)(-?eduskuntaryhmä)', '', 'g'))
    END AS party,
    constituency,
    is_active,
    CAST(birth_year AS INTEGER) AS birth_year,
    gender,
    profession,
    birth_place
FROM {{ source('raw', 'mps') }}
