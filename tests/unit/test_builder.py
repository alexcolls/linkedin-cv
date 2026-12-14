"""Builder behaviour: safe usernames, embedded logos and QR codes."""

import pytest

from linkedin_cv.pdf.builder import add_logos, build_cv, resolve_username
from linkedin_cv.pdf.template_manager import CVOptions


@pytest.mark.parametrize(
    ("data", "url", "expected"),
    [
        ({"username": "jane-doe"}, None, "jane-doe"),
        ({"username": "linkedin-profile"}, "https://www.linkedin.com/in/jane/", "jane"),
        ({}, "https://linkedin.com/in/jane?trk=x", "jane"),
        ({}, None, "cv"),
        ({"username": "../../etc/passwd"}, None, "_.._etc_passwd"),
        ({"username": "a/b\\c d"}, None, "a_b_c_d"),
        ({"username": ".."}, None, "cv"),
    ],
)
def test_resolve_username(data, url, expected):
    assert resolve_username(data, url) == expected


def test_resolved_username_never_escapes_output_dir(tmp_path):
    name = resolve_username({"username": "../../../outside"})
    assert (tmp_path / name).resolve().parent == tmp_path.resolve()


async def test_github_qr_code_only_when_a_github_profile_is_given(tmp_path):
    data = {"name": "Jo Doe", "username": "jo", "linkedin_url": "https://www.linkedin.com/in/jo/"}

    async def render(**opts):
        path = await build_cv(data, tmp_path, theme="minimal", output_format="html", **opts)
        return path.read_text()

    plain = await render()
    assert "QR code linking to the LinkedIn profile" in plain
    assert "GitHub" not in plain

    dev = await render(options=CVOptions(contact={"github": "jo-dev"}))
    assert "QR code linking to the GitHub profile" in dev
    assert "Scan for my GitHub profile" in dev

    off = await render(options=CVOptions(contact={"github": "jo-dev"}, qr_code=False))
    assert '<img class="qr-code"' not in off


async def test_github_readme_extras_are_fetched_only_when_asked(monkeypatch, tmp_path):
    asked = []
    readme = """
## Tech Stack
![Rust](https://img.shields.io/badge/Rust-000) ![Go](https://img.shields.io/badge/Go-00ADD8)

## Open Source
**Trading**
| Project | What it is |
| :-- | :-- |
| [**nexow**](https://github.com/jo/nexow) | Low-latency trading engine |
| [**Mine**](https://github.com/jo/mine) | Same name as a LinkedIn project |

**Apps**
| [**Nexow**](https://nexow.example) | The same project again |
"""

    async def fake_fetch(github):
        asked.append(github)
        if github == "no-readme":
            raise OSError("404")
        return readme

    monkeypatch.setattr("linkedin_cv.pdf.builder.fetch_readme", fake_fetch)
    data = {"name": "Jo Doe", "username": "jo", "projects": [{"name": "mine"}]}

    async def render(github, **flags):
        opts = CVOptions(contact={"github": github}, **flags)
        path = await build_cv(data, tmp_path, theme="minimal", output_format="html", options=opts)
        return path.read_text()

    plain = await render("jo-dev")
    assert asked == []
    assert "Rust · Go" not in plain and "nexow" not in plain

    both = await render("jo-dev", github_stack=True, github_projects=True)
    assert asked == ["jo-dev"]  # one README fetch for both
    assert "Rust · Go" in both
    assert "Low-latency trading engine" in both and "Trading" in both
    assert "Same name as a LinkedIn project" not in both  # LinkedIn's own entry wins
    assert "The same project again" not in both and "Apps" not in both  # first mention wins

    assert "nexow" not in await render("jo-dev", github_stack=True)
    missing = await render("no-readme", github_stack=True, github_projects=True)
    assert "Tech Stack" not in missing and "nexow" not in missing  # CV still written


async def test_logos_are_fetched_once_and_never_from_local_paths(monkeypatch):
    fetched = []

    async def fake_process(self, url):
        fetched.append(url)
        if "broken" in url:
            raise OSError("404")
        return f"data:image/jpeg;base64,{url[-1]}"

    monkeypatch.setattr("linkedin_cv.pdf.builder.ImageProcessor.process", fake_process)
    acme, broken = "https://cdn.example/acme/A", "https://cdn.example/broken/B"
    profile = {
        "experience": [
            {"company": "Acme", "logo_url": acme},
            {"company": "Acme", "logo_url": acme},
        ],
        "education": [{"institution": "Uni", "logo_url": broken}, {"logo_url": "/etc/passwd"}],
    }
    data = dict(profile)
    await add_logos(data)

    assert fetched == [acme, broken]  # deduplicated, local path never read
    assert [j["logo"] for j in data["experience"]] == ["data:image/jpeg;base64,A"] * 2
    assert [e["logo"] for e in data["education"]] == [None, None]  # falls back to initials
    assert "logo" not in profile["experience"][0]  # caller's entries untouched


async def test_library_api_writes_to_the_exact_path_given(tmp_path):
    import linkedin_cv as package

    assert {"minimal", "classic"} <= set(package.discover_themes())
    assert package.__version__
    target = tmp_path / "jobs" / "acme.html"
    path = await package.build_cv(
        {"name": "Jo Doe"}, theme="minimal", output_format="html", output_file=target
    )
    assert path == target
    assert "Jo Doe" in target.read_text()


async def test_build_cv_needs_somewhere_to_write():
    with pytest.raises(ValueError, match="output_dir or output_file"):
        await build_cv({"name": "Jo Doe"})
