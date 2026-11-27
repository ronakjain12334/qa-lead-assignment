"""Reusable HTTP client for the JSONPlaceholder API.

Wraps a ``requests.Session`` so every caller gets:
  * a single configurable base URL (``API_BASE_URL`` env var overrides the default)
  * a default timeout on every request (requests has none by default)
  * automatic retries with back-off for transient failures on idempotent methods
  * consistent logging of method, URL, status and elapsed time
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DEFAULT_BASE_URL = "https://jsonplaceholder.typicode.com"
DEFAULT_TIMEOUT = 10  # seconds

logger = logging.getLogger(__name__)


class ApiClient:
    """Thin, session-based wrapper around ``requests``."""

    def __init__(
        self,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        retries: int = 3,
    ) -> None:
        self.base_url = (base_url or os.getenv("API_BASE_URL", DEFAULT_BASE_URL)).rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        # Content-Type is set per request (only when a JSON body is sent).
        self.session.headers.update({"Accept": "application/json"})

        # Retry only idempotent methods so a retried POST can never create duplicates.
        retry_policy = Retry(
            total=retries,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET", "HEAD", "OPTIONS", "PUT", "DELETE"}),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry_policy)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        url = self.url(path)
        started = time.perf_counter()
        response = self.session.request(method, url, **kwargs)
        # Wall-clock time including retries; ``response.elapsed`` only covers the last attempt.
        response.total_elapsed = time.perf_counter() - started  # type: ignore[attr-defined]
        logger.info(
            "%s %s -> %s (%.0f ms)",
            method.upper(),
            url,
            response.status_code,
            response.elapsed.total_seconds() * 1000,
        )
        return response

    def get(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, json: Any = None, **kwargs: Any) -> requests.Response:
        return self.request("POST", path, json=json, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> requests.Response:
        return self.request("DELETE", path, **kwargs)

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> "ApiClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
