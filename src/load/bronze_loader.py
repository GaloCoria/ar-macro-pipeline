import logging
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pandas as pd

from config.settings import settings

logger = logging.getLogger(__name__)


def write_bronze_parquet(df: pd.DataFrame, table_name: str, bronze_dir: Path | None = None) -> Path:
    """Persist raw DataFrame as Parquet in the Bronze data lake layer."""
    target_dir = bronze_dir or settings.bronze_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = target_dir / f"{table_name}.parquet"

    if df.empty:
        raise ValueError(f"Cannot write empty DataFrame for table '{table_name}'")

    df.to_parquet(parquet_path, index=False, engine="pyarrow")
    logger.info("Wrote Bronze Parquet %s (%d rows)", parquet_path, len(df))
    return parquet_path


def load_parquet_to_duckdb(
    parquet_files: dict[str, Path],
    duckdb_path: Path | None = None,
) -> dict[str, int]:
    """Idempotently load Bronze Parquet files into DuckDB's raw schema."""
    db_path = duckdb_path or settings.resolved_duckdb_path
    db_path.parent.mkdir(parents=True, exist_ok=True)

    row_counts: dict[str, int] = {}
    run_ts = datetime.now(UTC).isoformat()

    with duckdb.connect(str(db_path)) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS raw")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS raw._pipeline_runs (
                run_timestamp VARCHAR,
                table_name VARCHAR,
                row_count BIGINT,
                parquet_path VARCHAR
            )
            """
        )

        for table_name, parquet_path in parquet_files.items():
            posix_path = parquet_path.resolve().as_posix()
            conn.execute(
                f"CREATE OR REPLACE TABLE raw.{table_name} AS "
                f"SELECT * FROM read_parquet('{posix_path}')"
            )
            count = conn.execute(f"SELECT COUNT(*) FROM raw.{table_name}").fetchone()[0]
            row_counts[table_name] = int(count)
            conn.execute(
                "INSERT INTO raw._pipeline_runs VALUES (?, ?, ?, ?)",
                [run_ts, table_name, int(count), posix_path],
            )
            logger.info("Loaded raw.%s into DuckDB (%d rows)", table_name, count)

    return row_counts
