from pathlib import Path
import duckdb

DB_PATH = Path("data/eduskunta.duckdb")

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
SELECT
    m.first_name,
    m.last_name,
    m.party,
    COUNT(*) AS disclosure_count
FROM mps AS m
INNER JOIN disclosures AS d
    ON m.person_id = d.person_id
WHERE d.detail NOT LIKE 'Ei ilmoitettavia%'
GROUP BY m.person_id, m.first_name, m.last_name, m.party
ORDER BY disclosure_count DESC
LIMIT 10
"""
print("mps disclosures")
rows = con.execute(query).fetchall()
for row in rows:
    print(row)

query2 = """
SELECT
    mp.first_name,
    mp.last_name,
    mp.party,
    COUNT(*) AS minister_roles 
FROM mps AS mp
INNER JOIN ministers AS mi
    ON mp.person_id = mi.person_id
GROUP BY mp.person_id, mp.first_name, mp.last_name, mp.party
ORDER BY count(*) DESC
LIMIT 10
"""
print("ministers")
rows = con.execute(query2).fetchall()
for row in rows:
    print(row)

con.close()
