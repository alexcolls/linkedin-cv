"""Builder behaviour: safe usernames and embedded logos."""

import pytest

from src.pdf.builder import add_logos, resolve_username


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


async def test_logos_are_fetched_once_and_never_from_local_paths(monkeypatch):
    fetched = []

    async def fake_process(self, url):
        fetched.append(url)
        if "broken" in url:
            raise OSError("404")
        return f"data:image/jpeg;base64,{url[-1]}"

    monkeypatch.setattr("src.pdf.builder.ImageProcessor.process", fake_process)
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
