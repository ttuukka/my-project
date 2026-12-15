from pathlib import Path
import duckdb

DB_PATH = Path("data/eduskunta.duckdb")
EXPORT_DIR = Path("data/marts")

MART_TABLES = [
    "dim_mps",
    "fct_disclosures",
    "fct_ministers",
    "fct_committees",
    "fct_education",
    "mart_party_disclosures",
    "mart_education_by_party_decade",
    "mart_minister_schools",
    "mart_party_education",
]


def export_marts() -> None:
    """Export dbt marts.* tables from DuckDB to UTF-8 CSV files for BI tools."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        for table in MART_TABLES:
            out_path = EXPORT_DIR / f"{table}.csv"
            con.execute(
                f"COPY marts.{table} TO '{out_path}' (HEADER, DELIMITER ',')"
            )
            count = con.execute(f"SELECT COUNT(*) FROM marts.{table}").fetchone()[0]
            print(f"Exported marts.{table} ({count} rows) -> {out_path}")
    finally:
        con.close()


if __name__ == "__main__":
    export_marts()
