"""Username resolution: it becomes a directory name, so it must be safe."""

import pytest

from src.pdf.builder import resolve_username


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
