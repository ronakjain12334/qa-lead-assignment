"""Task 4 - Playwright (pytest-playwright, sync API) against the practice page.

Run:  pytest tests/ui -v                 (headless Chromium)
      pytest tests/ui -v --headed --slowmo 300
      pytest tests/ui -v --browser firefox --browser webkit
"""

from __future__ import annotations

import pytest
from playwright.sync_api import BrowserContext, Dialog, Page, expect

from tests.ui.pages.practice_page import PracticePage

pytestmark = pytest.mark.ui


@pytest.mark.smoke
def test_page_loads(practice: PracticePage) -> None:
    expect(practice.page).to_have_title("Practice Page")
    expect(practice.radios).to_have_count(3)


@pytest.mark.parametrize("value", ["radio1", "radio2", "radio3"])
def test_radio_buttons_are_mutually_exclusive(practice: PracticePage, value: str) -> None:
    practice.radio(value).check()

    expect(practice.radio(value)).to_be_checked()
    for other in {"radio1", "radio2", "radio3"} - {value}:
        expect(practice.radio(other)).not_to_be_checked()


def test_autocomplete_selects_country(practice: PracticePage) -> None:
    practice.pick_country("ind", "India")

    expect(practice.autocomplete).to_have_value("India")


@pytest.mark.parametrize(("value", "label"), [("option1", "Option1"), ("option3", "Option3")])
def test_static_dropdown(practice: PracticePage, value: str, label: str) -> None:
    practice.dropdown.select_option(value)

    expect(practice.dropdown).to_have_value(value)
    expect(practice.dropdown.locator("option:checked")).to_have_text(label)


def test_checkboxes_check_and_uncheck(practice: PracticePage) -> None:
    for option in ("1", "2", "3"):
        practice.checkbox(option).check()
    expect(practice.page.locator("input[type='checkbox']:checked")).to_have_count(3)

    practice.checkbox("2").uncheck()

    expect(practice.checkbox("2")).not_to_be_checked()
    expect(practice.page.locator("input[type='checkbox']:checked")).to_have_count(2)


def test_alert_shows_entered_name(practice: PracticePage) -> None:
    messages: list[str] = []

    def handle(dialog: Dialog) -> None:
        messages.append(dialog.message)
        dialog.accept()

    practice.page.once("dialog", handle)
    practice.name_input.fill("Ronak")
    practice.alert_button.click()

    assert len(messages) == 1
    assert messages[0].startswith("Hello Ronak")
    expect(practice.name_input).to_have_value("")  # page clears the field


def test_confirm_can_be_dismissed(practice: PracticePage) -> None:
    dialogs: list[Dialog] = []

    def handle(dialog: Dialog) -> None:
        dialogs.append(dialog)
        dialog.dismiss()

    practice.page.once("dialog", handle)
    practice.name_input.fill("Ronak")
    practice.confirm_button.click()

    assert len(dialogs) == 1
    assert dialogs[0].type == "confirm"
    assert "Are you sure you want to confirm?" in dialogs[0].message


def test_hide_and_show_element(practice: PracticePage) -> None:
    expect(practice.displayed_text).to_be_visible()

    practice.hide_button.click()
    expect(practice.displayed_text).to_be_hidden()

    practice.show_button.click()
    expect(practice.displayed_text).to_be_visible()


def test_course_table_rows_and_price(practice: PracticePage) -> None:
    # Content comes from a third-party site: assert structure, not exact figures.
    assert practice.course_rows.count() > 0

    assert practice.course_price("Selenium Webdriver with Java") > 0


def test_fixed_header_table_total_matches_reported_total(practice: PracticePage) -> None:
    """Data-integrity check: sum of the Amount column == 'Total Amount Collected'."""
    amounts = practice.fixed_table_amounts()

    assert amounts, "no rows found in the fixed-header table"
    assert sum(amounts) == practice.reported_total()


def test_mouse_hover_reveals_menu(practice: PracticePage) -> None:
    expect(practice.hover_menu).to_be_hidden()

    practice.hover_button.hover()

    expect(practice.hover_menu).to_be_visible()
    expect(practice.hover_menu.get_by_role("link", name="Top")).to_be_visible()
    expect(practice.hover_menu.get_by_role("link", name="Reload")).to_be_visible()


def test_open_tab_opens_new_page(practice: PracticePage, context: BrowserContext) -> None:
    expect(practice.open_tab_link).to_have_attribute("target", "_blank")

    with context.expect_page() as new_page_info:
        practice.open_tab_link.click()
    new_page: Page = new_page_info.value
    new_page.wait_for_load_state("domcontentloaded")

    assert new_page.url.startswith("http") and new_page.url != practice.page.url
    assert len(context.pages) == 2
    new_page.close()


def test_iframe_is_present_and_loaded(practice: PracticePage) -> None:
    expect(practice.iframe).to_be_visible()

    # Resolve the frame from the element (waits for it) instead of racing page.frame().
    frame = practice.iframe.element_handle().content_frame()
    assert frame is not None, "iframe not attached"
    expect(practice.iframe).to_have_attribute("name", "iframe-name")
    expect(practice.page.frame_locator("#courses-iframe").locator("body")).to_be_attached()
