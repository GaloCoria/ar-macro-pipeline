import argparse
import logging
import os
import subprocess
import sys
from pathlib import Path

from config.settings import settings
from src.extract.argentinadatos import (
    extract_country_risk,
    extract_fx_quotes,
    extract_inflation_monthly,
)
from src.extract.bcra import extract_bcra_series
from src.extract.datos_gob import extract_indec_ipc
from src.extract.http_client import APIClient
from src.load.bronze_loader import load_parquet_to_duckdb, write_bronze_parquet

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def run_extract_and_load(start_date: str | None = None) -> dict[str, int]:
    """Run all API extractors, write Bronze Parquet files, and load DuckDB raw schema."""
    parquet_files: dict[str, Path] = {}

    with APIClient() as client:
        inflation_df = extract_inflation_monthly(client, start_date=start_date)
        datasets = {
            "bcra_series": extract_bcra_series(client, start_date=start_date),
            "fx_quotes": extract_fx_quotes(client, start_date=start_date),
            "inflation_monthly": inflation_df,
            "indec_ipc": extract_indec_ipc(
                client,
                start_date=start_date,
                inflation_fallback_df=inflation_df,
            ),
            "country_risk": extract_country_risk(client, start_date=start_date),
        }

    for table_name, df in datasets.items():
        parquet_files[table_name] = write_bronze_parquet(df, table_name)

    return load_parquet_to_duckdb(parquet_files)


def run_dbt_build() -> None:
    """Execute dbt build (run + test) for Silver and Gold layers."""
    dbt_dir = settings.dbt_project_dir
    env = os.environ.copy()
    env["DUCKDB_PATH"] = settings.resolved_duckdb_path.resolve().as_posix()

    dbt_executable = Path(sys.executable).parent / ("dbt.exe" if os.name == "nt" else "dbt")
    cmd = [
        str(dbt_executable) if dbt_executable.exists() else "dbt",
        "build",
        "--profiles-dir",
        str(dbt_dir),
        "--project-dir",
        str(dbt_dir),
    ]
    logger.info("Running dbt build: %s", " ".join(cmd))
    subprocess.run(cmd, env=env, check=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Argentine Macroeconomic Batch ELT Pipeline (BCRA + INDEC + DolarApi)"
    )
    parser.add_argument(
        "--step",
        choices=["all", "extract-load", "transform"],
        default="all",
        help="Pipeline stage to execute (default: all).",
    )
    parser.add_argument(
        "--start-date",
        default=None,
        help="Override extraction start date (YYYY-MM-DD).",
    )
    return parser.parse_args()


def main() -> None:
    configure_logging()
    args = parse_args()

    logger.info("Starting ar-macro-pipeline (step=%s)", args.step)

    if args.step in ("all", "extract-load"):
        counts = run_extract_and_load(start_date=args.start_date)
        logger.info("Bronze load complete: %s", counts)

    if args.step in ("all", "transform"):
        run_dbt_build()
        logger.info("dbt build (Silver + Gold + data quality tests) complete!")

    logger.info("Pipeline finished successfully.")


if __name__ == "__main__":
    main()
