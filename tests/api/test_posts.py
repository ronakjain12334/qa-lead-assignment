"""Task 2 - /posts: status, response time, schema (pydantic + jsonschema), CRUD."""

from __future__ import annotations

import jsonschema
import pytest
from pydantic import TypeAdapter, ValidationError

from api.client import ApiClient
from api.schemas import POST_JSON_SCHEMA, Post

pytestmark = pytest.mark.api

REQUIRED_KEYS = {"userId", "id", "title", "body"}


@pytest.mark.smoke
def test_get_posts_returns_200_and_json(api_client: ApiClient) -> None:
    response = api_client.get("/posts")

    assert response.status_code == 200
    assert "application/json" in response.headers["Content-Type"]


@pytest.mark.smoke
def test_get_posts_response_time_under_sla(api_client: ApiClient, max_response_time: float) -> None:
    response = api_client.get("/posts")
    elapsed = response.total_elapsed

    assert elapsed < max_response_time, f"/posts took {elapsed:.3f}s (SLA {max_response_time}s)"


def test_posts_count_and_unique_ids(all_posts: list[dict]) -> None:
    ids = [post["id"] for post in all_posts]

    assert len(all_posts) == 100
    assert len(ids) == len(set(ids)), "duplicate post ids returned"


def test_every_post_has_required_keys(all_posts: list[dict]) -> None:
    missing = {p.get("id"): REQUIRED_KEYS - p.keys() for p in all_posts if REQUIRED_KEYS - p.keys()}

    assert not missing, f"posts missing keys: {missing}"


def test_posts_schema_pydantic(all_posts: list[dict]) -> None:
    try:
        TypeAdapter(list[Post]).validate_python(all_posts)
    except ValidationError as exc:
        pytest.fail(f"Pydantic schema validation failed:\n{exc}")


def test_posts_schema_jsonschema(all_posts: list[dict]) -> None:
    validator = jsonschema.Draft202012Validator(POST_JSON_SCHEMA)
    errors = sorted(validator.iter_errors(all_posts), key=lambda e: list(e.path))

    assert not errors, "\n".join(f"{list(e.path)}: {e.message}" for e in errors[:10])


@pytest.mark.parametrize("post_id", [1, 50, 100])
def test_get_single_post(api_client: ApiClient, post_id: int) -> None:
    response = api_client.get(f"/posts/{post_id}")

    assert response.status_code == 200
    post = Post.model_validate(response.json())
    assert post.id == post_id


@pytest.mark.parametrize("bad_id", [0, 101, 99999])
def test_get_nonexistent_post_returns_404(api_client: ApiClient, bad_id: int) -> None:
    response = api_client.get(f"/posts/{bad_id}")

    assert response.status_code == 404
    assert response.json() == {}


def test_filter_posts_by_user(api_client: ApiClient) -> None:
    response = api_client.get("/posts", params={"userId": 1})

    assert response.status_code == 200
    posts = response.json()
    assert posts, "expected posts for userId=1"
    assert all(p["userId"] == 1 for p in posts)


def test_create_post_echoes_payload(api_client: ApiClient, new_post_payload: dict) -> None:
    response = api_client.post("/posts", json=new_post_payload)

    assert response.status_code == 201
    created = response.json()
    assert created["title"] == new_post_payload["title"]
    assert created["body"] == new_post_payload["body"]
    assert created["userId"] == new_post_payload["userId"]
    assert isinstance(created["id"], int)


def test_delete_post(api_client: ApiClient) -> None:
    response = api_client.delete("/posts/1")

    assert response.status_code in (200, 204)
