from pathlib import Path

import duckdb
import pandas as pd
import pytest

from src.load.bronze_loader import load_parquet_to_duckdb, write_bronze_parquet


def test_write_bronze_parquet_raises_on_empty_df(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Cannot write empty DataFrame"):
        write_bronze_parquet(pd.DataFrame(), "empty_table", bronze_dir=tmp_path)


def test_bronze_load_is_idempotent(tmp_path: Path) -> None:
    bronze_dir = tmp_path / "bronze"
    db_path = tmp_path / "warehouse" / "test.duckdb"

    df = pd.DataFrame(
        [
            {"fecha": "2026-11-29", "casa": "blue", "compra": 1670.0, "venta": 1690.0},
            {"fecha": "2026-11-30", "casa": "blue", "compra": 1675.0, "venta": 1695.0},
        ]
    )

    parquet_path = write_bronze_parquet(df, "fx_quotes", bronze_dir=bronze_dir)
    assert parquet_path.exists()

    # Load twice to verify idempotency (no duplicate rows in raw table)
    counts_first = load_parquet_to_duckdb({"fx_quotes": parquet_path}, duckdb_path=db_path)
    counts_second = load_parquet_to_duckdb({"fx_quotes": parquet_path}, duckdb_path=db_path)

    assert counts_first["fx_quotes"] == 2
    assert counts_second["fx_quotes"] == 2

    with duckdb.connect(str(db_path), read_only=True) as conn:
        raw_count = conn.execute("SELECT COUNT(*) FROM raw.fx_quotes").fetchone()[0]
        run_logs = conn.execute("SELECT COUNT(*) FROM raw._pipeline_runs").fetchone()[0]

    assert raw_count == 2
    assert run_logs == 2
