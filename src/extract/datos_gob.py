import logging
from datetime import UTC, datetime

import httpx
import pandas as pd

from config.settings import settings
from src.extract.argentinadatos import extract_inflation_monthly
from src.extract.http_client import APIClient

logger = logging.getLogger(__name__)


def _build_ipc_from_inflation(
    inflation_df: pd.DataFrame,
    series_id: str,
    ingested_at: str,
) -> pd.DataFrame:
    """Build a synthetic compounded IPC index (base 100) from monthly inflation (%) rows."""
    clean = inflation_df.dropna(subset=["fecha", "valor"]).copy()
    if clean.empty:
        return pd.DataFrame()

    clean["month_start"] = (
        pd.to_datetime(clean["fecha"]).dt.to_period("M").dt.to_timestamp().dt.strftime("%Y-%m-%d")
    )
    clean["valor"] = pd.to_numeric(clean["valor"], errors="coerce")
    clean = clean.dropna(subset=["valor"])
    clean = (
        clean.sort_values("fecha")
        .drop_duplicates(subset=["month_start"], keep="last")
        .sort_values("month_start")
        .reset_index(drop=True)
    )

    clean["ipc_index"] = (100.0 * (1.0 + clean["valor"] / 100.0).cumprod()).round(4)

    return pd.DataFrame(
        {
            "series_id": f"{series_id}_fallback",
            "fecha": clean["month_start"],
            "ipc_index": clean["ipc_index"],
            "source": "argentinadatos_inflacion_fallback",
            "ingested_at": ingested_at,
        }
    )


def extract_indec_ipc(
    client: APIClient,
    start_date: str | None = None,
    inflation_fallback_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Extract official INDEC IPC Nivel General Nacional index from datos.gob.ar.

    Falls back to a synthetic compounded IPC index built from ArgentinaDatos
    monthly inflation if datos.gob.ar is unavailable (e.g. HTTP 5xx / timeout).
    """
    min_date = start_date or settings.start_date
    series_id = settings.indec_ipc_series_id
    ingested_at = datetime.now(UTC).isoformat()

    try:
        payload = client.get_json(
            settings.datos_gob_base_url,
            params={
                "ids": series_id,
                "start_date": min_date,
                "limit": 1000,
                "sort": "asc",
            },
        )
    except httpx.HTTPError as exc:
        logger.warning(
            "datos.gob.ar INDEC IPC unavailable (%s); falling back to synthetic IPC "
            "from ArgentinaDatos monthly inflation",
            exc,
        )
        fallback_source = (
            inflation_fallback_df
            if inflation_fallback_df is not None
            else extract_inflation_monthly(client, start_date=min_date)
        )
        df = _build_ipc_from_inflation(fallback_source, series_id, ingested_at)
        if df.empty:
            raise
        logger.info(
            "ArgentinaDatos fallback IPC (%s_fallback): generated %d rows",
            series_id,
            len(df),
        )
        return df

    records = [
        {
            "series_id": series_id,
            "fecha": row[0],
            "ipc_index": row[1],
            "source": "datos_gob_ar_indec",
            "ingested_at": ingested_at,
        }
        for row in payload.get("data", [])
        if len(row) >= 2
    ]

    df = pd.DataFrame(records)
    logger.info("datos.gob.ar INDEC IPC (%s): extracted %d rows", series_id, len(df))
    return df
