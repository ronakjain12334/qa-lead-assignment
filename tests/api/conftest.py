from __future__ import annotations

import os
from collections.abc import Iterator

import pytest

from api.client import ApiClient

# The SLA under test. Override with MAX_RESPONSE_TIME=3 on slow networks / CI runners.
MAX_RESPONSE_TIME = float(os.getenv("MAX_RESPONSE_TIME", "2"))


@pytest.fixture(scope="session")
def api_client() -> Iterator[ApiClient]:
    """One HTTP session (connection pool) shared by the whole run."""
    with ApiClient() as client:
        yield client


@pytest.fixture(scope="session")
def max_response_time() -> float:
    return MAX_RESPONSE_TIME


@pytest.fixture(scope="session")
def all_posts(api_client: ApiClient) -> list[dict]:
    """Fetched once and reused by every test that only needs to read posts."""
    response = api_client.get("/posts")
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def new_post_payload() -> dict:
    return {"title": "QA Lead assignment", "body": "Created by the pytest suite", "userId": 1}
