"""Files the tool reads and writes are found wherever the package itself lives."""

from pathlib import Path

import linkedin_cv.cli as cli
from linkedin_cv.scraper.linkedin_scraper import LinkedInScraper


def test_session_lives_in_the_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert Path(LinkedInScraper().session_file) == tmp_path / ".session" / "linkedin_session.json"


def test_banner_ships_with_the_package():
    assert (Path(cli.__file__).parent / "assets" / "banner.txt").is_file()
