"""Offline tests for the Task 1 script's validation and error handling.

No network: the HTTP layer is replaced with fakes via monkeypatch.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import requests

from api.client import ApiClient
from scripts import fetch_posts as fp

pytestmark = pytest.mark.unit

SAMPLE = [{"userId": 1, "id": i, "title": f"t{i}", "body": f"b{i}"} for i in range(1, 8)]


class FakeResponse:
    def __init__(self, status: int = 200, payload: object = SAMPLE, text: str | None = None):
        self.status_code = status
        self._payload = payload
        self.text = text if text is not None else json.dumps(payload)

    def json(self) -> object:
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


@pytest.fixture
def client():
    with ApiClient(base_url="http://example.invalid") as c:
        yield c


def _stub(monkeypatch: pytest.MonkeyPatch, client: ApiClient, result: object) -> None:
    def fake_get(path: str, **kwargs: object) -> FakeResponse:
        if isinstance(result, Exception):
            raise result
        return result  # type: ignore[return-value]

    monkeypatch.setattr(client, "get", fake_get)


def test_happy_path_saves_first_five(monkeypatch, client, tmp_path: Path) -> None:
    _stub(monkeypatch, client, FakeResponse())
    out = tmp_path / "nested" / "posts.json"

    assert fp.run(out, 5, client=client) == 0
    saved = json.loads(out.read_text())
    assert [p["id"] for p in saved] == [1, 2, 3, 4, 5]


def test_non_200_status_is_validation_failure(monkeypatch, client, tmp_path: Path) -> None:
    _stub(monkeypatch, client, FakeResponse(status=503, payload={}, text="Service Unavailable"))

    assert fp.run(tmp_path / "x.json", 5, client=client) == 1
    assert not (tmp_path / "x.json").exists()


def test_missing_keys_reports_every_bad_post() -> None:
    posts = [{"userId": 1, "id": 1, "title": "ok", "body": "ok"}, {"id": 2, "title": "x"}, {"id": 3}]

    with pytest.raises(fp.PostValidationError) as exc:
        fp.validate_post_keys(posts)

    message = str(exc.value)
    assert "2 invalid post(s)" in message
    assert "id=2" in message and "id=3" in message


def test_non_object_item_is_rejected() -> None:
    with pytest.raises(fp.PostValidationError, match="not an object"):
        fp.validate_post_keys([["not", "a", "dict"]])


def test_empty_list_is_rejected() -> None:
    with pytest.raises(fp.PostValidationError, match="No posts"):
        fp.validate_post_keys([])


def test_invalid_json_body(monkeypatch, client) -> None:
    _stub(monkeypatch, client, FakeResponse(payload=ValueError("bad json"), text="<html>"))

    with pytest.raises(fp.PostValidationError, match="not valid JSON"):
        fp.fetch_all_posts(client)


def test_non_list_body(monkeypatch, client) -> None:
    _stub(monkeypatch, client, FakeResponse(payload={"error": "nope"}))

    with pytest.raises(fp.PostValidationError, match="JSON array"):
        fp.fetch_all_posts(client)


@pytest.mark.parametrize(
    "error",
    [requests.exceptions.Timeout("slow"), requests.exceptions.ConnectionError("dns")],
    ids=["timeout", "connection-error"],
)
def test_network_errors_return_exit_code_2(monkeypatch, client, tmp_path: Path, error) -> None:
    _stub(monkeypatch, client, error)

    assert fp.run(tmp_path / "x.json", 5, client=client) == 2


def test_run_rejects_non_positive_count(monkeypatch, client, tmp_path: Path) -> None:
    _stub(monkeypatch, client, FakeResponse())

    assert fp.run(tmp_path / "x.json", 0, client=client) == 1


def test_unwritable_output_returns_exit_code_2(monkeypatch, client, tmp_path: Path) -> None:
    _stub(monkeypatch, client, FakeResponse())
    blocker = tmp_path / "file"
    blocker.write_text("x")

    assert fp.run(blocker / "posts.json", 5, client=client) == 2


def test_count_must_be_positive(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        fp.save_posts(SAMPLE, tmp_path / "x.json", count=0)
