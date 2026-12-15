from pathlib import Path
import duckdb

DB_PATH = Path("data/eduskunta.duckdb")
CSV_DIR = Path("data/processed")

con = duckdb.connect(str(DB_PATH))

tables = ["mps", "disclosures", "ministers"]

for table in tables:
    csv_path = CSV_DIR / f"{table}.csv"
    con.execute(
        f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT * FROM read_csv_auto('{csv_path}')
        """
    )
    count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"Rows in {table}: {count}")


con.close()
