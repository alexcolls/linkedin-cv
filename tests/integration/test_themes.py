"""Every theme through the real Jinja + WeasyPrint pipeline, checked with pypdf."""

import base64
import io

import pytest
from PIL import Image
from pypdf import PdfReader

from linkedin_cv.pdf.generator import PDFGenerator
from linkedin_cv.pdf.template_manager import CVOptions, discover_themes
from linkedin_cv.utils.qr_generator import QRGenerator

THEMES = sorted(discover_themes())

# The sample profile is ~2 pages of content. These ceilings catch the classic
# WeasyPrint failure where flex/grid layouts push whole sections to new pages.
MAX_PAGES = {"classic": 5, "creative": 3, "executive": 3}


@pytest.fixture(scope="module")
def full_profile():
    import json
    from pathlib import Path

    data = json.loads((Path(__file__).parents[2] / "examples" / "sample_profile.json").read_text())
    img = io.BytesIO()
    Image.new("RGB", (64, 64), "#3366ff").save(img, "JPEG")
    data["profile_image_data"] = (
        "data:image/jpeg;base64," + base64.b64encode(img.getvalue()).decode()
    )
    data["linkedin_url"] = "https://www.linkedin.com/in/avery-quinn/"
    data["qr_code"] = QRGenerator().generate(data["linkedin_url"])
    return data


def _pdf(theme, data, tmp_path, **opts):
    out = tmp_path / f"{theme}.pdf"
    PDFGenerator(theme=theme, options=CVOptions(**opts)).generate(data, str(out))
    reader = PdfReader(out)
    text = " ".join(page.extract_text() for page in reader.pages)
    # casefold: some themes uppercase headings with CSS text-transform
    return reader, " ".join(text.split()).casefold()


@pytest.mark.parametrize("theme", THEMES)
def test_theme_renders_full_profile(theme, full_profile, tmp_path):
    reader, text = _pdf(theme, full_profile, tmp_path, contact={"github": "averyq"})

    assert 1 <= len(reader.pages) <= MAX_PAGES.get(theme, 2), f"{theme}: {len(reader.pages)} pages"
    for expected in (
        "Avery Quinn",
        "Northwind Labs",
        "Contoso Payments",
        "Universitat Politècnica de Catalunya",
        "avery.quinn@example.com",
        "github.com/averyq",
        "Certified Kubernetes Administrator",
        "OpenTelemetry",  # tech_stack
    ):
        assert expected.casefold() in text, f"{theme}: missing {expected!r}"
    images = [img for page in reader.pages for img in page.images]
    assert len(images) >= 2, f"{theme}: photo and QR code should be embedded"


@pytest.mark.parametrize("theme", THEMES)
def test_github_projects_render_in_every_theme(theme, tmp_path):
    project = {
        "name": "tracekit",
        "url": "https://github.com/example/tracekit",
        "description": "Go tracing",
    }
    data = {
        "name": "Jo Doe",
        "github_projects": [{"category": "Open source", "projects": [project]}],
    }
    _, text = _pdf(theme, data, tmp_path)
    for expected in ("tracekit", "go tracing", "open source"):
        assert expected in text, f"{theme}: missing {expected!r}"


@pytest.mark.parametrize("theme", THEMES)
def test_experience_starts_on_first_two_pages(theme, full_profile, tmp_path):
    reader, _ = _pdf(theme, full_profile, tmp_path)
    first_pages = " ".join(p.extract_text() for p in reader.pages[:2])
    assert "Staff Software Engineer" in first_pages
    assert "Northwind Labs" in first_pages


@pytest.mark.parametrize("theme", ["minimal", "midnight", "modern"])
def test_hidden_sections_are_absent(theme, full_profile, tmp_path):
    _, text = _pdf(theme, full_profile, tmp_path, hide_sections={"education", "certifications"})
    assert "universitat de valència" not in text
    assert "certified kubernetes administrator" not in text
    assert "northwind labs" in text


@pytest.mark.parametrize(("size", "points"), [("A4", (595, 842)), ("Letter", (612, 792))])
def test_page_size(size, points, full_profile, tmp_path):
    reader, _ = _pdf("minimal", full_profile, tmp_path, page_size=size)
    box = reader.pages[0].mediabox
    assert (round(float(box.width)), round(float(box.height))) == points


def test_no_photo_and_no_qr(full_profile, tmp_path):
    reader, _ = _pdf("aurora", full_profile, tmp_path, show_photo=False, qr_code=False)
    assert not [img for page in reader.pages for img in page.images]


def test_overridden_identity_reaches_pdf(full_profile, tmp_path):
    _, text = _pdf(
        "terminal",
        full_profile,
        tmp_path,
        profile={"name": "Sam Rivera", "headline": "Principal Engineer"},
        contact={"phone": "+1 555 0100"},
        links=[("Portfolio", "https://sam.example")],
    )
    assert "sam rivera" in text and "principal engineer" in text
    assert "+1 555 0100" in text and "sam.example" in text
    assert "avery quinn" not in text


def test_minimal_profile_does_not_crash_any_theme(tmp_path):
    """Scrapes without login often yield just a name: every theme must cope."""
    for theme in THEMES:
        _, text = _pdf(
            theme,
            {"name": "Only Name", "experience": [{"title": "Dev", "company": None}]},
            tmp_path,
        )
        assert "only name" in text, theme
