from pathlib import Path
import duckdb

DB_PATH = Path("data/eduskunta.duckdb")
CSV_DIR = Path("data/processed")
TABLES = ["mps", "disclosures", "ministers", "committees", "education", "terms"]


def load_raw_tables(con: duckdb.DuckDBPyConnection) -> None:
    """Create the raw schema and load all processed CSVs into raw.* tables."""
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")

    for table in TABLES:
        csv_path = CSV_DIR / f"{table}.csv"
        con.execute(
            f"""
            CREATE OR REPLACE TABLE raw.{table} AS
            SELECT * FROM read_csv_auto('{csv_path}')
            """
        )
        count = con.execute(f"SELECT COUNT(*) FROM raw.{table}").fetchone()[0]
        print(f"Rows in raw.{table}: {count}")


def main() -> None:
    """Connect to DuckDB and refresh all raw tables."""
    con = duckdb.connect(str(DB_PATH))
    try:
        load_raw_tables(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
