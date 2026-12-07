import logging
from datetime import UTC, datetime

import pandas as pd

from config.settings import settings
from src.extract.http_client import APIClient

logger = logging.getLogger(__name__)


def extract_fx_quotes(client: APIClient, start_date: str | None = None) -> pd.DataFrame:
    """Extract historical daily USD exchange rates across all market types from ArgentinaDatos."""
    min_date = start_date or settings.start_date
    ingested_at = datetime.now(UTC).isoformat()

    url = f"{settings.argentinadatos_base_url}/cotizaciones/dolares"
    data = client.get_json(url)
    df = pd.DataFrame(data)
    if df.empty:
        return df

    df = df[df["fecha"] >= min_date].copy()
    df["source"] = "argentinadatos_dolares"
    df["ingested_at"] = ingested_at
    logger.info("ArgentinaDatos FX quotes: extracted %d rows (>= %s)", len(df), min_date)
    return df


def extract_inflation_monthly(client: APIClient, start_date: str | None = None) -> pd.DataFrame:
    """Extract monthly inflation (%) series from ArgentinaDatos."""
    min_date = start_date or settings.start_date
    ingested_at = datetime.now(UTC).isoformat()

    url = f"{settings.argentinadatos_base_url}/finanzas/indices/inflacion"
    data = client.get_json(url)
    df = pd.DataFrame(data)
    if df.empty:
        return df

    df = df[df["fecha"] >= min_date].copy()
    df["source"] = "argentinadatos_inflacion"
    df["ingested_at"] = ingested_at
    logger.info("ArgentinaDatos monthly inflation: extracted %d rows (>= %s)", len(df), min_date)
    return df


def extract_country_risk(client: APIClient, start_date: str | None = None) -> pd.DataFrame:
    """Extract historical EMBI+ country risk (bps) from ArgentinaDatos."""
    min_date = start_date or settings.start_date
    ingested_at = datetime.now(UTC).isoformat()

    url = f"{settings.argentinadatos_base_url}/finanzas/indices/riesgo-pais"
    data = client.get_json(url)
    df = pd.DataFrame(data)
    if df.empty:
        return df

    df = df[df["fecha"] >= min_date].copy()
    df["source"] = "argentinadatos_riesgo_pais"
    df["ingested_at"] = ingested_at
    logger.info("ArgentinaDatos country risk: extracted %d rows (>= %s)", len(df), min_date)
    return df
