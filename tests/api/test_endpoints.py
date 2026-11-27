"""Task 2 - one parameterized test matrix across multiple resources.

Each row declares the endpoint, its pydantic model and the expected record
count, so adding coverage for a new resource is a one-line change.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError

from api.client import ApiClient
from api.schemas import Album, Comment, Post, Todo, User

pytestmark = pytest.mark.api

ENDPOINTS = [
    pytest.param("/posts", Post, 100, id="posts"),
    pytest.param("/comments", Comment, 500, id="comments"),
    pytest.param("/users", User, 10, id="users"),
    pytest.param("/albums", Album, 100, id="albums"),
    pytest.param("/todos", Todo, 200, id="todos"),
]


@pytest.mark.parametrize(("endpoint", "model", "expected_count"), ENDPOINTS)
def test_endpoint_status_time_and_schema(
    api_client: ApiClient,
    max_response_time: float,
    endpoint: str,
    model: type[BaseModel],
    expected_count: int,
) -> None:
    response = api_client.get(endpoint)

    assert response.status_code == 200, f"{endpoint} -> {response.status_code}"
    elapsed = response.total_elapsed
    assert elapsed < max_response_time, f"{endpoint} took {elapsed:.3f}s"

    data = response.json()
    assert len(data) == expected_count

    try:
        TypeAdapter(list[model]).validate_python(data)
    except ValidationError as exc:
        pytest.fail(f"{endpoint} schema mismatch ({exc.error_count()} errors):\n{exc}")


@pytest.mark.parametrize(
    ("parent", "child", "foreign_key"),
    [
        pytest.param("posts/1", "comments", "postId", id="post-comments"),
        pytest.param("users/1", "posts", "userId", id="user-posts"),
        pytest.param("users/1", "todos", "userId", id="user-todos"),
    ],
)
def test_nested_resources_belong_to_parent(
    api_client: ApiClient, parent: str, child: str, foreign_key: str
) -> None:
    response = api_client.get(f"/{parent}/{child}")

    assert response.status_code == 200
    items = response.json()
    assert items, f"/{parent}/{child} returned no items"
    parent_id = int(parent.split("/")[1])
    assert all(item[foreign_key] == parent_id for item in items)
