import logging
from datetime import UTC, datetime

import pandas as pd

from config.settings import settings
from src.extract.http_client import APIClient

logger = logging.getLogger(__name__)


def extract_indec_ipc(client: APIClient, start_date: str | None = None) -> pd.DataFrame:
    """Extract official INDEC IPC Nivel General Nacional index from datos.gob.ar."""
    min_date = start_date or settings.start_date
    series_id = settings.indec_ipc_series_id
    ingested_at = datetime.now(UTC).isoformat()

    payload = client.get_json(
        settings.datos_gob_base_url,
        params={
            "ids": series_id,
            "start_date": min_date,
            "limit": 1000,
            "sort": "asc",
        },
    )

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
