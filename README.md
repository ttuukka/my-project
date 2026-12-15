# Eduskunta MP Money & Influence Tracker (ELT Pipeline)

End-to-end Data Engineering ELT pipeline built on the **Finnish Parliament (Eduskunta) Open Data API**, transforming raw JSON + nested Finnish XML (`XmlDataFi`) into a tested **Medallion (`raw` → `staging` → `marts`) Star Schema** in **DuckDB** with **dbt**, automated via **GitHub Actions**, and served through a **Streamlit** dashboard.

---

## Architecture

```text
Eduskunta Open Data API (MemberOfParliament)
        │
        ▼  [1. Extract]     src/start.py
data/raw/members_of_parliament.json  (2,677 MPs, 1907–present)
        │
        ▼  [2. Parse]       src/parse_xml.py  (single-pass ElementTree XML parser)
data/processed/{mps, disclosures, ministers, committees}.csv
        │
        ▼  [3. Load]        src/load_duckdb.py
DuckDB: raw.{mps, disclosures, ministers, committees}
        │
        ▼  [4. Transform]   dbt build (dbt_project/)
DuckDB: staging.{stg_mps, stg_disclosures, stg_ministers, stg_committees}  (views)
        marts.{dim_mps, fct_disclosures, fct_ministers, fct_committees, mart_party_disclosures}  (tables)
        + 37 automated dbt data quality tests (unique, not_null, relationships)
        │
        ▼  [5. Consume]     app.py (Streamlit) / src/query_duckdb.py
Interactive dashboard reading strictly from marts.*
```

---

## Tech Stack
- **Extraction & Parsing:** Python 3.11, `requests` (`Session`, pagination, error handling), `xml.etree.ElementTree`, `csv`, `pathlib`
- **Analytical Database:** DuckDB (`raw` → `staging` → `marts` schemas)
- **Transformations & Data Quality:** `dbt-core` + `dbt-duckdb` (9 models, 37 automated tests)
- **Orchestration & CI:** `src/run_pipeline.py` + GitHub Actions (`.github/workflows/pipeline.yml` on push, PR, and weekly cron)
- **Consumption:** Streamlit (`app.py`) reading strictly from `marts.*`

---

## Project Structure

```text
.
├── .github/workflows/
│   └── pipeline.yml             # CI + weekly scheduled ELT pipeline run
├── dbt_project/
│   ├── dbt_project.yml          # Medallion materialization config (views -> tables)
│   ├── profiles.yml             # DuckDB connection (supports DUCKDB_PATH env var)
│   ├── macros/
│   │   └── generate_schema_name.sql
│   └── models/
│       ├── staging/             # Cleaned 1:1 views + sources.yml + tests
│       └── marts/               # Star schema tables + mart_party_disclosures + tests
├── src/
│   ├── start.py                 # Paginated Eduskunta API extractor -> data/raw/
│   ├── parse_xml.py             # Single-pass XmlDataFi parser -> data/processed/*.csv
│   ├── load_duckdb.py           # Idempotent DuckDB raw.* loader
│   ├── run_pipeline.py          # Single-command pipeline orchestrator (--skip-extract)
│   └── query_duckdb.py          # CLI verification queries against marts.*
├── app.py                       # Streamlit dashboard (reads marts.* only)
└── requirements.txt
```

---

## Quickstart

### 1. Create virtual environment & install dependencies
```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run the full ELT pipeline (Extract → Parse → Load → dbt build)
```bash
python src/run_pipeline.py
```
*(After the first download, you can re-run Parse → Load → dbt locally in a few seconds with `python src/run_pipeline.py --skip-extract`.)*

### 3. Launch the Streamlit dashboard
```bash
streamlit run app.py
```

---

## Data Quality & Modeling Highlights
- **Raw preservation:** `data/raw/` and `raw.*` preserve original API records (including `'Ei ilmoitettavia...'` declarations and historical date strings).
- **Staging standardization:** Trims leading whitespace in surnames, resolves Finnish parliamentary groups & constituencies (`current → most recent past` fallback, 100% coverage across 2,677 MPs), maps long Finnish disclosure headers into 9 clean Finnish `category_group` labels, converts `'Ei ilmoitettavia%'` to `NULL`, and parses both `DD.MM.YYYY` and historical year-only dates.
- **Automated testing:** 37 dbt tests verify primary keys (`unique`, `not_null`) and foreign-key referential integrity (`relationships`) across `staging` and `marts` on every run.
