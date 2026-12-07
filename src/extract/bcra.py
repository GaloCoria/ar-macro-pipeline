import logging
from datetime import UTC, date, datetime

import pandas as pd

from config.settings import settings
from src.extract.http_client import APIClient

logger = logging.getLogger(__name__)


def extract_bcra_series(
    client: APIClient,
    start_date: str | None = None,
    end_date: str | None = None,
    variables: dict[int, str] | None = None,
) -> pd.DataFrame:
    """Extract historical monetary series from BCRA API v4.0 with pagination."""
    desde = start_date or settings.start_date
    hasta = end_date or date.today().isoformat()
    var_map = variables or settings.bcra_variables
    ingested_at = datetime.now(UTC).isoformat()

    rows: list[dict] = []

    for var_id, var_slug in var_map.items():
        offset = 0
        limit = 1000
        fetched_for_var = 0

        while True:
            url = f"{settings.bcra_base_url}/Monetarias/{var_id}"
            payload = client.get_json(
                url,
                params={"desde": desde, "hasta": hasta, "limit": limit, "offset": offset},
            )
            results = payload.get("results", [])
            if not results:
                break

            detalle = results[0].get("detalle", [])
            if not detalle:
                break

            for item in detalle:
                rows.append(
                    {
                        "variable_id": var_id,
                        "variable_name": var_slug,
                        "fecha": item.get("fecha"),
                        "valor": item.get("valor"),
                        "source": "bcra_api_v4",
                        "ingested_at": ingested_at,
                    }
                )

            fetched_for_var += len(detalle)
            total_count = payload.get("metadata", {}).get("resultset", {}).get("count", 0)
            offset += limit
            if len(detalle) < limit or offset >= total_count:
                break

        logger.info("BCRA variable %s (%s): extracted %d rows", var_id, var_slug, fetched_for_var)

    return pd.DataFrame(rows)
