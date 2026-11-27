"""Page Object for https://rahulshettyacademy.com/AutomationPractice/.

Locators live here once; tests describe behaviour, not selectors.
"""

from __future__ import annotations

import os
import re

from playwright.sync_api import Locator, Page

PRACTICE_URL = os.getenv(
    "PRACTICE_URL", "https://rahulshettyacademy.com/AutomationPractice/"
)


class PracticePage:
    def __init__(self, page: Page) -> None:
        self.page = page

        # Radio / checkbox / dropdown
        self.radios: Locator = page.locator("input[name='radioButton']")
        self.dropdown: Locator = page.locator("#dropdown-class-example")

        # Autocomplete
        self.autocomplete: Locator = page.locator("#autocomplete")
        self.suggestions: Locator = page.locator("li.ui-menu-item div")

        # Window / tab
        self.open_tab_link: Locator = page.locator("#opentab")

        # Alerts
        self.name_input: Locator = page.locator("#name")
        self.alert_button: Locator = page.locator("#alertbtn")
        self.confirm_button: Locator = page.locator("#confirmbtn")

        # Show / hide
        self.displayed_text: Locator = page.locator("#displayed-text")
        self.hide_button: Locator = page.locator("#hide-textbox")
        self.show_button: Locator = page.locator("#show-textbox")

        # Tables (both tables share id="product", so scope by name / container)
        self.course_rows: Locator = page.locator("table[name='courses'] tbody tr:has(td)")
        self.fixed_amount_cells: Locator = page.locator(".tableFixHead tbody tr td:nth-child(4)")
        self.total_amount: Locator = page.locator(".totalAmount")

        # Mouse hover
        self.hover_button: Locator = page.locator("#mousehover")
        self.hover_menu: Locator = page.locator(".mouse-hover-content")

        # iFrame
        self.iframe: Locator = page.locator("#courses-iframe")

    # ---- navigation -------------------------------------------------------
    def open(self) -> "PracticePage":
        self.page.goto(PRACTICE_URL, wait_until="domcontentloaded")
        return self

    # ---- actions ----------------------------------------------------------
    def radio(self, value: str) -> Locator:
        return self.page.locator(f"input[name='radioButton'][value='{value}']")

    def checkbox(self, option: str) -> Locator:
        return self.page.locator(f"#checkBoxOption{option}")

    def pick_country(self, partial: str, country: str) -> None:
        # press_sequentially fires real key events, which jQuery UI listens for
        self.autocomplete.press_sequentially(partial, delay=100)
        self.suggestions.filter(has_text=re.compile(rf"^{re.escape(country)}$")).click()

    def course_price(self, course_name: str) -> int:
        row = self.course_rows.filter(has_text=course_name).first
        return int(row.locator("td").nth(2).inner_text().strip())

    def fixed_table_amounts(self) -> list[int]:
        return [int(t.strip()) for t in self.fixed_amount_cells.all_inner_texts()]

    def reported_total(self) -> int:
        # "Total Amount Collected: 296"
        return int(self.total_amount.inner_text().split(":")[-1].strip())
