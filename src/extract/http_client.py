import logging
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from config.settings import settings

logger = logging.getLogger(__name__)


class APIClient:
    """Resilient HTTP client with exponential backoff retries for public APIs."""

    def __init__(self, timeout: int | None = None) -> None:
        self.timeout = timeout or settings.http_timeout_seconds
        self._client = httpx.Client(
            timeout=self.timeout,
            headers={"User-Agent": "ar-macro-pipeline/0.1.0"},
            follow_redirects=True,
        )

    def __enter__(self) -> "APIClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((httpx.TransportError, httpx.HTTPStatusError)),
    )
    def get_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        logger.debug("GET %s params=%s", url, params)
        response = self._client.get(url, params=params)
        response.raise_for_status()
        return response.json()
