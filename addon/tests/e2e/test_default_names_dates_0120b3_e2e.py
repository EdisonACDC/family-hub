"""0.12.0b3: a default name Family Hub gave (a category such as "Famiglia") is shown in the page's
language until the family renames it, and dates on screen follow the page's language:
01.12.2026 in German, 01/12/2026 in Italian and English, the same as the date field's placeholder.
A name the family chose is shown as it is."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Browser, Page, expect

from tests.e2e.conftest import Stack
from tests.e2e.test_layout_071_e2e import _open
from tests.e2e.test_tablet import _device

DATE_PATTERN = {
    "de": r"^\d{2}\.\d{2}\.\d{4}$",
    "it": r"^\d{2}/\d{2}/\d{4}$",
    "en": r"^\d{2}/\d{2}/\d{4}$",
}
PLACEHOLDER = {"de": "TT.MM.JJJJ", "it": "gg/mm/aaaa", "en": "dd/mm/yyyy"}
CATEGORY = {"de": "Familie", "it": "Famiglia", "en": "Family"}


def _family_language(stack: Stack, language: str) -> None:
    stack.fake.config["family"] = {**stack.fake.config.get("family", {}), "language": language}


def _open_new_event(page: Page) -> None:
    page.locator("[data-i18n='sNew']").first.click()
    expect(page.locator("input[name='date']")).to_be_visible(timeout=5000)


@pytest.mark.parametrize("language", ["de", "it", "en"])
def test_default_category_name_and_date_follow_the_page_language(
    stack_full: Stack, browser: Browser, language: str
) -> None:
    _family_language(stack_full, language)
    try:
        with _device(browser, 1024, 768) as page:
            _open(page, stack_full)
            expect(page.locator("body[data-ready='1']")).to_be_attached(timeout=8000)
            _open_new_event(page)

            # The date shown in the form uses the page's date format, not gg/mm/aaaa.
            value = page.locator("input[name='date']").input_value()
            assert re.match(DATE_PATTERN[language], value), value

            # The date field's placeholder agrees with the format it shows.
            expect(page.locator("input[name='date']")).to_have_attribute(
                "placeholder", PLACEHOLDER[language]
            )

            # The default category is listed under its name in the page's language.
            options = page.locator("select option").all_inner_texts()
            assert CATEGORY[language] in options, options
            if language != "it":
                assert "Famiglia" not in options, options
    finally:
        _family_language(stack_full, "it")
