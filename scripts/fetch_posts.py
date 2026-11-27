"""Task 1 - API automation with requests.

Fetches all posts from JSONPlaceholder, validates the status code and the
shape of every post, then saves the first N posts to a local JSON file.

Usage:
    python -m scripts.fetch_posts
    python -m scripts.fetch_posts --count 5 --output output/first_5_posts.json

Exit codes: 0 success, 1 validation failure, 2 network/HTTP/parse error.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

import requests

from api.client import ApiClient

REQUIRED_KEYS: frozenset[str] = frozenset({"userId", "id", "title", "body"})
EXPECTED_STATUS = 200

logger = logging.getLogger("fetch_posts")


class PostValidationError(Exception):
    """Raised when the API response does not match the expected contract."""


def fetch_all_posts(client: ApiClient) -> list[dict[str, Any]]:
    """GET /posts, check the status code and return the parsed JSON list."""
    try:
        response = client.get("/posts")
    except requests.exceptions.Timeout as exc:
        raise ConnectionError(f"Request timed out after {client.timeout}s") from exc
    except requests.exceptions.RequestException as exc:
        raise ConnectionError(f"Request failed: {exc}") from exc

    validate_status_code(response, EXPECTED_STATUS)

    try:
        payload = response.json()
    except ValueError as exc:
        raise PostValidationError("Response body is not valid JSON") from exc

    if not isinstance(payload, list):
        raise PostValidationError(f"Expected a JSON array, got {type(payload).__name__}")
    return payload


def validate_status_code(response: requests.Response, expected: int = EXPECTED_STATUS) -> None:
    if response.status_code != expected:
        raise PostValidationError(
            f"Expected status {expected}, got {response.status_code}: {response.text[:200]}"
        )
    logger.info("Status code %s OK", response.status_code)


def validate_post_keys(posts: list[dict[str, Any]], required: frozenset[str] = REQUIRED_KEYS) -> None:
    """Every post must be an object containing all required keys.

    Collects *all* failures before raising so one run reports every bad record.
    """
    if not posts:
        raise PostValidationError("No posts returned")

    errors: list[str] = []
    for index, post in enumerate(posts):
        if not isinstance(post, dict):
            errors.append(f"item {index} is {type(post).__name__}, not an object")
            continue
        missing = required - post.keys()
        if missing:
            errors.append(f"post id={post.get('id', '?')} (index {index}) missing {sorted(missing)}")

    if errors:
        raise PostValidationError(f"{len(errors)} invalid post(s):\n  " + "\n  ".join(errors))
    logger.info("All %d posts contain keys %s", len(posts), sorted(required))


def save_posts(posts: list[dict[str, Any]], output_path: Path, count: int = 5) -> Path:
    if count < 1:
        raise ValueError("count must be >= 1")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    subset = posts[:count]
    output_path.write_text(json.dumps(subset, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Saved %d post(s) to %s", len(subset), output_path)
    return output_path


def run(output: Path, count: int, client: ApiClient | None = None) -> int:
    if count < 1:
        logger.error("--count must be >= 1")
        return 1
    owns_client = client is None
    client = client or ApiClient()
    try:
        posts = fetch_all_posts(client)
        logger.info("Fetched %d posts", len(posts))
        validate_post_keys(posts)
        save_posts(posts, output, count)
        return 0
    except PostValidationError as exc:
        logger.error("Validation failed: %s", exc)
        return 1
    except ConnectionError as exc:
        logger.error("Network error: %s", exc)
        return 2
    except OSError as exc:
        logger.error("Could not write %s: %s", output, exc)
        return 2
    finally:
        if owns_client:
            client.close()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch and validate JSONPlaceholder posts")
    parser.add_argument("--output", type=Path, default=Path("output/first_5_posts.json"))
    parser.add_argument("--count", type=int, default=5, help="number of posts to save")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s")
    args = parse_args(argv)
    return run(args.output, args.count)


if __name__ == "__main__":
    sys.exit(main())
