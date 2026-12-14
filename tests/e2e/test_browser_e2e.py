"""Open exported HTML CVs in a real (headless) Chromium."""

import pytest

from linkedin_cv.pdf.template_manager import discover_themes


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    """One HTML export per theme, produced by the real CLI."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    out = tmp_path_factory.mktemp("html")
    files = {}
    for theme in discover_themes():
        subprocess.run(
            [
                sys.executable,
                "-m",
                "linkedin_cv.cli",
                "--no-banner",
                "--from-json",
                root / "examples" / "sample_profile.json",
                "--photo",
                root / "examples" / "avatar.jpg",
                "--github",
                "averyq",
                "--format",
                "html",
                "--theme",
                theme,
                "-o",
                out / theme,
            ],
            cwd=root,
            env={**os.environ, "PYTHONPATH": str(root)},
            check=True,
            capture_output=True,
        )
        (files[theme],) = (out / theme).rglob("*.html")
    return files


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1100, "height": 1400})
    page = context.new_page()
    # Keep the test hermetic: web fonts are optional, the CV must not depend on them.
    page.route(
        "**/*",
        lambda route: route.abort() if route.request.url.startswith("http") else route.continue_(),
    )
    yield page
    context.close()


@pytest.mark.parametrize("theme", sorted(discover_themes()))
def test_cv_renders_in_browser(theme, exported, page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(exported[theme].as_uri())

    assert page.locator("body").get_attribute("class").startswith(f"theme-{theme}")
    assert "Avery Quinn" in page.locator("h1").first.inner_text().title()
    assert page.locator('a[href="mailto:avery.quinn@example.com"]').count() == 1
    assert page.locator('a[href="https://github.com/averyq"]').count() == 1

    photo = page.locator(".profile-photo img").first
    assert photo.is_visible()
    assert photo.evaluate("img => img.complete && img.naturalWidth > 0")

    # Content actually laid out (not collapsed / hidden by broken CSS).
    assert page.get_by_text("Northwind Labs").first.is_visible()
    height = page.evaluate("document.documentElement.scrollHeight")
    assert height > 1000, f"{theme}: page suspiciously short ({height}px)"
    assert not errors, errors


def test_theme_colours_are_applied(exported, page):
    page.goto(exported["midnight"].as_uri())
    bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
    assert bg == "rgb(5, 8, 16)"  # dark screen backdrop, not default white
    primary = page.evaluate(
        "getComputedStyle(document.documentElement).getPropertyValue('--primary-color').trim()"
    )
    assert primary == "#22d3ee"


def test_screenshot_is_not_blank(exported, page, tmp_path):
    page.goto(exported["aurora"].as_uri())
    shot = page.screenshot(full_page=False)
    from io import BytesIO

    from PIL import Image

    colours = Image.open(BytesIO(shot)).convert("RGB").getcolors(maxcolors=1_000_000)
    assert colours and len(colours) > 50  # a real rendering, not a flat page
