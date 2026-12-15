import argparse
import logging
from pathlib import Path
import subprocess
import sys
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DBT_BIN = Path(sys.executable).parent / "dbt"


def run_step(name: str, command: list[str]) -> None:
    """Run a single pipeline step, logging duration and failing fast on error."""
    logger.info("START: %s", name)
    start = time.perf_counter()

    subprocess.run(command, cwd=PROJECT_ROOT, check=True)

    elapsed = time.perf_counter() - start
    logger.info("DONE:  %s (%.2fs)", name, elapsed)


def main() -> None:
    """Orchestrate Extract -> Parse -> Load -> dbt build."""
    parser = argparse.ArgumentParser(
        description="Run the Eduskunta ELT pipeline end-to-end."
    )
    parser.add_argument(
        "--skip-extract",
        action="store_true",
        help="Skip API download and reuse existing raw JSON.",
    )
    parser.add_argument(
        "--input",
        type=str,
        default=None,
        help="Optional path to a raw members JSON file (e.g. CI fixture).",
    )
    args = parser.parse_args()

    total_start = time.perf_counter()
    python = sys.executable

    steps: list[tuple[str, list[str]]] = []
    if not args.skip_extract:
        steps.append(("1. Extract (Eduskunta API)", [python, "src/start.py"]))
    else:
        logger.info("SKIP:  1. Extract (--skip-extract enabled)")

    parse_cmd = [python, "src/parse_xml.py"]
    if args.input:
        parse_cmd.extend(["--input", args.input])

    steps.extend(
        [
            ("2. Parse XML -> CSVs", parse_cmd),
            ("3. Load CSVs -> DuckDB raw.*", [python, "src/load_duckdb.py"]),
            (
                "4. dbt build (staging + marts + tests)",
                [
                    str(DBT_BIN),
                    "build",
                    "--project-dir",
                    "dbt_project",
                    "--profiles-dir",
                    "dbt_project",
                ],
            ),
        ]
    )

    for name, command in steps:
        run_step(name, command)

    total_elapsed = time.perf_counter() - total_start
    logger.info("PIPELINE SUCCEEDED in %.2fs", total_elapsed)


if __name__ == "__main__":
    main()
