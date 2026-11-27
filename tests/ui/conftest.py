from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import Page

from tests.ui.pages.practice_page import PracticePage

ARTIFACTS = Path("reports/screenshots")


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict) -> dict:
    """Extend pytest-playwright's defaults: fixed viewport, no flaky timing."""
    return {**browser_context_args, "viewport": {"width": 1366, "height": 900}}


@pytest.fixture
def practice(page: Page) -> PracticePage:
    page.set_default_timeout(10_000)
    return PracticePage(page).open()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    """Save a full-page screenshot whenever a UI test fails."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed and "page" in item.fixturenames:
        page: Page = item.funcargs["page"]
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        path = ARTIFACTS / f"{item.name}.png"
        try:
            page.screenshot(path=str(path), full_page=True)
            report.sections.append(("screenshot", str(path)))
        except Exception:  # browser may already be gone
            pass
