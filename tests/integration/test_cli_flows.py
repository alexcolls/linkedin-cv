"""CLI flows through click's runner with real rendering (no browser, no network)."""

import json

from click.testing import CliRunner

from linkedin_cv.cli import main


def _run(*args):
    return CliRunner().invoke(main, ["--no-banner", *args], catch_exceptions=False)


def _only_file(directory, pattern):
    files = list(directory.glob(pattern))
    assert len(files) == 1, files
    return files[0]


def test_from_json_to_html_with_overrides(sample_profile_path, avatar_path, tmp_path):
    result = _run(
        "--from-json",
        str(sample_profile_path),
        "--format",
        "html",
        "--theme",
        "midnight",
        "--palette",
        "rose",
        "--photo",
        str(avatar_path),
        "--photo-shape",
        "rounded",
        "--email",
        "hire@me.dev",
        "--github",
        "octo",
        "--link",
        "Portfolio=https://portfolio.example",
        "--hide",
        "courses",
        "-o",
        str(tmp_path),
    )
    assert result.exit_code == 0, result.output
    html = _only_file(tmp_path / "avery-quinn", "*.html").read_text()

    assert 'class="theme-midnight photo-rounded"' in html
    assert "--primary-color: #be123c;" in html  # rose palette
    assert 'href="mailto:hire@me.dev"' in html
    assert 'href="https://github.com/octo"' in html
    assert 'href="https://portfolio.example"' in html
    assert "data:image/jpeg;base64," in html
    assert "section-courses" not in html


def test_from_json_to_pdf(sample_profile_path, tmp_path):
    result = _run(
        "--from-json", str(sample_profile_path), "--theme", "terminal", "-o", str(tmp_path)
    )
    assert result.exit_code == 0, result.output
    assert _only_file(tmp_path / "avery-quinn", "*.pdf").read_bytes().startswith(b"%PDF")


def test_html_file_flow(sample_profile_html, tmp_path):
    page = tmp_path / "saved.html"
    page.write_text(sample_profile_html)
    result = _run("--html-file", str(page), "--format", "html", "-o", str(tmp_path / "out"))
    assert result.exit_code == 0, result.output
    (html_file,) = (tmp_path / "out").rglob("*.html")
    assert "John Doe" in html_file.read_text()


def test_html_file_to_json_then_back_to_cv(sample_profile_html, tmp_path):
    page = tmp_path / "saved.html"
    page.write_text(sample_profile_html)
    out = tmp_path / "out"

    result = _run("--html-file", str(page), "--json", "-o", str(out))
    assert result.exit_code == 0, result.output
    (json_file,) = out.rglob("profile_data.json")
    data = json.loads(json_file.read_text())
    assert data["name"] == "John Doe"
    assert data["_metadata"]["has_meaningful_data"] is True

    result = _run("--generate-pdf", json_file.parent.name, "--format", "html", "-o", str(out))
    assert result.exit_code == 0, result.output
    assert json_file.exists(), "source JSON must survive so it can be re-rendered"
    assert list(json_file.parent.glob("*.html"))


def test_missing_photo_exits_nonzero(sample_profile_path, tmp_path):
    result = _run(
        "--from-json",
        str(sample_profile_path),
        "--photo",
        str(tmp_path / "nope.jpg"),
        "-o",
        str(tmp_path),
    )
    assert result.exit_code == 1
    assert "Could not load photo" in result.output


def test_invalid_json_exits_nonzero(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("[1, 2, 3]")
    result = _run("--from-json", str(bad), "-o", str(tmp_path))
    assert result.exit_code == 1
    assert "JSON object" in result.output
