"""Loading a whole LinkedIn list: entries behind "Show more" render only once scrolled to."""

from types import SimpleNamespace

import pytest

from linkedin_cv.scraper import linkedin_scraper
from linkedin_cv.scraper.linkedin_scraper import LinkedInScraper

ENTRY = '[componentkey^="entity-collection-item"]'


class FakeListPage:
    """10 roles shown, 6 more behind "Show more" that appear only when scrolled into view."""

    def __init__(self, shown=10, hidden=6):
        self.rendered, self.hidden, self.pending = shown, hidden, 0
        self.mouse = SimpleNamespace(wheel=self._wheel)

    async def _wheel(self, dx, dy):
        self.rendered += self.pending
        self.pending = 0

    async def evaluate(self, script):
        return True  # always at the bottom: the list is short

    def locator(self, selector):
        if selector == ENTRY:
            return _Locator(lambda: self.rendered)
        return SimpleNamespace(get_by_role=lambda *a, **k: _Locator(self._buttons, self._click))

    def _buttons(self):
        return 1 if self.hidden else 0  # "Show more" turns into "Show less" once used

    def _click(self):
        self.pending, self.hidden = self.hidden, 0


class _Locator:
    def __init__(self, count, click=None):
        self._count, self._click = count, click
        self.first = self

    async def count(self):
        return self._count()

    async def click(self, timeout=None):
        self._click()


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_):
        return None

    monkeypatch.setattr(linkedin_scraper.asyncio, "sleep", instant)


async def test_show_all_scrolls_in_entries_revealed_by_show_more():
    page = FakeListPage()
    await LinkedInScraper()._show_all(page)
    assert page.rendered == 16


async def test_show_all_stops_when_there_is_no_button():
    page = FakeListPage(hidden=0)
    await LinkedInScraper()._show_all(page)
    assert page.rendered == 10
