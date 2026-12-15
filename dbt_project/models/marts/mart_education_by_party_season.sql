WITH seasons (season_start_year, season_label, season_start, season_end) AS (
    VALUES
        (1907, '1907–1908', DATE '1907-05-22', DATE '1908-07-31'),
        (1908, '1908–1909', DATE '1908-08-01', DATE '1909-05-31'),
        (1909, '1909–1910', DATE '1909-06-01', DATE '1910-02-28'),
        (1910, '1910–1911', DATE '1910-03-01', DATE '1911-01-31'),
        (1911, '1911–1914', DATE '1911-02-01', DATE '1914-02-01'),
        (1914, '1914–1917', DATE '1914-02-02', DATE '1917-04-03'),
        (1917, '1917–1919', DATE '1917-04-04', DATE '1919-03-31'),
        (1919, '1919–1922', DATE '1919-04-01', DATE '1922-09-04'),
        (1922, '1922–1924', DATE '1922-09-05', DATE '1924-04-30'),
        (1924, '1924–1927', DATE '1924-05-01', DATE '1927-09-01'),
        (1927, '1927–1929', DATE '1927-09-02', DATE '1929-07-31'),
        (1929, '1929–1930', DATE '1929-08-01', DATE '1930-10-20'),
        (1930, '1930–1933', DATE '1930-10-21', DATE '1933-08-31'),
        (1933, '1933–1936', DATE '1933-09-01', DATE '1936-08-31'),
        (1936, '1936–1939', DATE '1936-09-01', DATE '1939-08-31'),
        (1939, '1939–1945', DATE '1939-09-01', DATE '1945-04-05'),
        (1945, '1945–1948', DATE '1945-04-06', DATE '1948-07-21'),
        (1948, '1948–1951', DATE '1948-07-22', DATE '1951-07-20'),
        (1951, '1951–1954', DATE '1951-07-21', DATE '1954-03-28'),
        (1954, '1954–1958', DATE '1954-03-29', DATE '1958-07-21'),
        (1958, '1958–1962', DATE '1958-07-22', DATE '1962-02-19'),
        (1962, '1962–1966', DATE '1962-02-20', DATE '1966-04-04'),
        (1966, '1966–1970', DATE '1966-04-05', DATE '1970-03-22'),
        (1970, '1970–1972', DATE '1970-03-23', DATE '1972-01-21'),
        (1972, '1972–1975', DATE '1972-01-22', DATE '1975-09-26'),
        (1975, '1975–1979', DATE '1975-09-27', DATE '1979-03-23'),
        (1979, '1979–1983', DATE '1979-03-24', DATE '1983-03-25'),
        (1983, '1983–1987', DATE '1983-03-26', DATE '1987-03-20'),
        (1987, '1987–1991', DATE '1987-03-21', DATE '1991-03-21'),
        (1991, '1991–1995', DATE '1991-03-22', DATE '1995-03-23'),
        (1995, '1995–1999', DATE '1995-03-24', DATE '1999-03-23'),
        (1999, '1999–2003', DATE '1999-03-24', DATE '2003-03-18'),
        (2003, '2003–2007', DATE '2003-03-19', DATE '2007-03-20'),
        (2007, '2007–2011', DATE '2007-03-21', DATE '2011-04-19'),
        (2011, '2011–2015', DATE '2011-04-20', DATE '2015-04-21'),
        (2015, '2015–2019', DATE '2015-04-22', DATE '2019-04-16'),
        (2019, '2019–2023', DATE '2019-04-17', DATE '2023-04-04'),
        (2023, '2023–',     DATE '2023-04-05', DATE '2027-04-30')
),

mp_seasons AS (
    SELECT DISTINCT
        s.season_start_year,
        s.season_label,
        t.person_id
    FROM seasons AS s
    INNER JOIN {{ ref('stg_terms') }} AS t
        ON t.start_date <= s.season_end
       AND COALESCE(t.end_date, DATE '2099-12-31') >= s.season_start
)

SELECT
    ms.season_start_year,
    ms.season_label,
    m.party,
    COUNT(*) AS mp_count,
    ROUND(AVG(CAST(m.has_higher_education AS DOUBLE)), 4) AS higher_ed_share,
    ROUND(AVG(CAST(m.has_masters_or_higher AS DOUBLE)), 4) AS masters_or_higher_share
FROM mp_seasons AS ms
INNER JOIN {{ ref('dim_mps') }} AS m
    ON ms.person_id = m.person_id
WHERE m.party IN (
    'Kokoomus',
    'SDP',
    'Keskusta',
    'Perussuomalaiset',
    'Vasemmistoliitto',
    'Vihreät',
    'RKP',
    'Kristillisdemokraatit'
)
GROUP BY ms.season_start_year, ms.season_label, m.party
ORDER BY ms.season_start_year, m.party
