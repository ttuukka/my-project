from pathlib import Path
import duckdb

DB_PATH = Path("data/eduskunta.duckdb")


def run_query(con: duckdb.DuckDBPyConnection, title: str, query: str) -> None:
    """Execute a SQL query and print its rows under a heading."""
    print(f"\n=== {title} ===")
    for row in con.execute(query).fetchall():
        print(row)


def main() -> None:
    """Run example analytical queries against the dbt marts schema."""
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        run_query(
            con,
            "Sidonnaisuudet eduskuntaryhmittäin (nykyiset kansanedustajat)",
            """
            SELECT *
            FROM marts.mart_party_disclosures
            """,
        )

        run_query(
            con,
            "Top 10 kansanedustajaa todellisten sidonnaisuuksien määrän mukaan",
            """
            SELECT full_name, party, disclosure_count
            FROM marts.dim_mps
            WHERE is_active
            ORDER BY disclosure_count DESC
            LIMIT 10
            """,
        )

        run_query(
            con,
            "Pauli Kiurun sidonnaisuudet kategorioittain",
            """
            SELECT category_group, COUNT(*) AS item_count
            FROM marts.fct_disclosures
            WHERE full_name = 'Pauli Kiuru'
            GROUP BY category_group
            ORDER BY item_count DESC
            """,
        )

        run_query(
            con,
            "Top 10 kansanedustajaa ministerinimitysten määrän mukaan",
            """
            SELECT full_name, party, minister_role_count
            FROM marts.dim_mps
            ORDER BY minister_role_count DESC
            LIMIT 10
            """,
        )
    finally:
        con.close()


if __name__ == "__main__":
    main()
