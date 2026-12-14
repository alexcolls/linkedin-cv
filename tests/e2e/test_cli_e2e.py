"""The real ``linkedin-cv`` executable, run as a subprocess."""

from pypdf import PdfReader


def _output(tmp_path, pattern):
    files = sorted(tmp_path.rglob(pattern))
    assert files, f"no {pattern} under {tmp_path}"
    return files[-1]


def test_help_and_themes(cli):
    help_ = cli("--help")
    assert help_.returncode == 0
    assert "--photo" in help_.stdout and "--palette" in help_.stdout

    themes = cli("--list-themes")
    assert themes.returncode == 0
    assert "terminal" in themes.stdout and "ocean" in themes.stdout


def test_json_to_pdf_with_every_kind_of_option(cli, tmp_path, sample_profile_path, avatar_path):
    result = cli(
        "--from-json",
        sample_profile_path,
        "--theme",
        "elegant",
        "--palette",
        "royal",
        "--photo",
        avatar_path,
        "--photo-shape",
        "square",
        "--name",
        "Avery Q. Quinn",
        "--email",
        "avery@example.org",
        "--phone",
        "+44 20 7946 0000",
        "--github",
        "averyq",
        "--website",
        "averyquinn.dev",
        "--link",
        "Talks=https://talks.example",
        "--hide",
        "publications",
        "--page-size",
        "Letter",
        "-o",
        tmp_path / "out",
    )
    assert result.returncode == 0, result.stdout + result.stderr

    reader = PdfReader(_output(tmp_path, "*.pdf"))
    text = " ".join(" ".join(p.extract_text() for p in reader.pages).split())
    for expected in (
        "Avery Q. Quinn",
        "avery@example.org",
        "+44 20 7946 0000",
        "github.com/averyq",
        "talks.example",
    ):
        assert expected in text, expected
    assert "Exactly-once payments at scale" not in text  # hidden publication
    assert round(float(reader.pages[0].mediabox.width)) == 612  # Letter
    assert any(page.images for page in reader.pages)  # the photo


def test_json_to_html(cli, tmp_path, sample_profile_path):
    result = cli(
        "--from-json",
        sample_profile_path,
        "--format",
        "html",
        "--theme",
        "terminal",
        "-o",
        tmp_path,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    html = _output(tmp_path, "*.html").read_text()
    assert html.startswith("<!DOCTYPE html>")
    assert "theme-terminal" in html


def test_user_errors_exit_nonzero_with_a_message(cli, tmp_path, sample_profile_path):
    bad_colour = cli(
        "--from-json", sample_profile_path, "--color-primary", "not-a-colour", "-o", tmp_path
    )
    assert bad_colour.returncode == 1
    assert "colo" in bad_colour.stdout.lower()

    missing_photo = cli(
        "--from-json", sample_profile_path, "--photo", "missing.jpg", "-o", tmp_path
    )
    assert missing_photo.returncode == 1
    assert "Could not load photo" in missing_photo.stdout

    bad_theme = cli("--theme", "nope")
    assert bad_theme.returncode == 2
    assert not list(tmp_path.rglob("*.pdf"))
