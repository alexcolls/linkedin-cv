"""build_cv end to end: photo loading, QR codes, output layout, parser → renderer."""

import base64
import io
import re

import pytest
from PIL import Image

from linkedin_cv.pdf.builder import build_cv
from linkedin_cv.pdf.template_manager import CVOptions
from linkedin_cv.scraper.parser import ProfileParser
from linkedin_cv.utils.image_processor import ImageProcessor


def _embedded_photo(html: str) -> Image.Image:
    match = re.search(r'class="profile-photo"><img src="data:image/jpeg;base64,([^"]+)"', html)
    assert match, "photo not embedded"
    return Image.open(io.BytesIO(base64.b64decode(match.group(1))))


async def test_local_photo_is_cropped_square_and_embedded(sample_profile, tmp_path):
    photo = tmp_path / "portrait.png"
    Image.new("RGBA", (300, 600), (255, 0, 0, 128)).save(photo)  # tall, with alpha

    out = await build_cv(
        sample_profile,
        tmp_path,
        theme="minimal",
        output_format="html",
        options=CVOptions(photo=str(photo)),
    )

    img = _embedded_photo(out.read_text())
    assert img.size == (300, 300)
    assert img.mode == "RGB"


async def test_exif_rotation_is_applied(sample_profile, tmp_path):
    photo = tmp_path / "phone.jpg"
    exif = Image.Exif()
    exif[0x0112] = 6  # "rotate 90° clockwise to display"
    Image.new("RGB", (800, 400), "white").save(photo, exif=exif)

    data = await ImageProcessor(max_size=1000, use_cache=False).process(str(photo))
    img = Image.open(io.BytesIO(base64.b64decode(data.split(",", 1)[1])))
    assert img.size == (400, 400)


async def test_missing_explicit_photo_fails_loudly(sample_profile, tmp_path):
    with pytest.raises(ValueError, match="Could not load photo"):
        await build_cv(
            sample_profile, tmp_path, options=CVOptions(photo=str(tmp_path / "nope.jpg"))
        )


async def test_unreachable_scraped_photo_is_skipped(sample_profile, tmp_path, monkeypatch):
    async def boom(self, url):
        raise ValueError("offline")

    monkeypatch.setattr(ImageProcessor, "process", boom)
    data = {**sample_profile, "profile_picture_url": "https://media.licdn.com/x.jpg"}
    out = await build_cv(data, tmp_path, output_format="html")
    assert 'class="profile-photo"' not in out.read_text()


async def test_output_layout_and_qr_code(sample_profile, tmp_path):
    url = "https://www.linkedin.com/in/avery-quinn/"
    out = await build_cv(
        sample_profile, tmp_path, theme="aurora", output_format="html", profile_url=url
    )

    assert out.parent == tmp_path / "avery-quinn"
    assert re.fullmatch(r"avery-quinn_aurora_\d{8}_\d{6}\.html", out.name)
    html = out.read_text()
    assert 'class="qr-code" src="data:image/png;base64,' in html
    assert f'href="{url}"' in html  # LinkedIn contact defaults to the profile URL


async def test_qr_code_can_be_disabled(sample_profile, tmp_path):
    out = await build_cv(
        sample_profile,
        tmp_path,
        output_format="html",
        options=CVOptions(qr_code=False),
        profile_url="https://www.linkedin.com/in/x/",
    )
    assert 'class="qr-code"' not in out.read_text()


async def test_pdf_output(sample_profile, tmp_path):
    out = await build_cv(sample_profile, tmp_path, theme="elegant")
    assert out.suffix == ".pdf"
    assert out.read_bytes().startswith(b"%PDF")


async def test_parsed_html_to_cv(sample_profile_html, tmp_path):
    """Saved LinkedIn page → parser → renderer, no network."""
    data = ProfileParser().parse(sample_profile_html)
    out = await build_cv(data, tmp_path, theme="modern", output_format="html")
    html = out.read_text()
    assert "John Doe" in html
    assert "Senior Software Engineer" in html


async def test_custom_template_receives_contact_items(sample_profile, tmp_path):
    template = tmp_path / "mine.html"
    template.write_text(
        "<h1>{{ name }}</h1>{% for c in contact_items %}<a href='{{ c.href }}'>{{ c.label }}</a>{% endfor %}"
    )
    out = await build_cv(
        sample_profile,
        tmp_path,
        output_format="html",
        template_path=str(template),
        options=CVOptions(contact={"github": "octo"}),
    )
    html = out.read_text()
    assert "<h1>Avery Quinn</h1>" in html
    assert "href='https://github.com/octo'" in html
