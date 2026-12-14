"""Read a developer's tech stack and projects from their GitHub profile README (github.com/<user>/<user>)."""

import re
from typing import Any, Dict, List, Union

import aiohttp

TechStack = List[Dict[str, Union[str, List[str]]]]  # [{"category": str, "skills": [str]}]

_USER = re.compile(
    r"^(?:https?://)?(?:www\.)?(?:github\.com/)?([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/?$"
)
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_STACK_TITLE = re.compile(r"tech|stack|skills|tools|languages", re.I)
_BOLD_LINE = re.compile(r"^\*\*(.+?)\*\*:?\s*$")
_BADGE = re.compile(r'!\[([^\]]+)\]\(|<img\b[^>]*?\balt="([^"]+)"', re.I)
# | [**name**](https://...) | what it is |
_PROJECT_ROW = re.compile(r"^\|\s*\[([^\]]+)\]\((https?://[^)\s]+)\)\s*\|\s*([^|]*?)\s*\|")


def github_username(value: str) -> str:
    """``you``, ``github.com/you`` or ``https://github.com/you/`` → ``you``."""
    match = _USER.match((value or "").strip())
    if not match:
        raise ValueError(f"Not a GitHub username or profile URL: {value!r}")
    return match.group(1)


def _label(text: str) -> str:
    return re.sub(r"^[^\w(.]+", "", text.replace("*", "")).strip(" :")  # drop emoji, bold


def parse_tech_stack(markdown: str) -> TechStack:
    """The badges (alt text) under a "Tech Stack"/"Skills"/"Tools" heading, by sub-heading.

    Sub-groups are ``**Bold lines**`` or deeper headings; badges before the first
    one go under "Tech". Everything outside that section (follower badges...) is ignored.
    """
    groups: Dict[str, List[str]] = {}
    level = 0  # heading level of the stack section, 0 while outside it
    category = "Tech"
    for line in markdown.splitlines():
        line = line.strip()
        heading = _HEADING.match(line)
        if heading:
            depth, title = len(heading.group(1)), heading.group(2)
            if level and depth <= level:
                break  # the next section of the same rank: done
            if level:
                category = _label(title)
            elif _STACK_TITLE.search(title):
                level = depth
            continue
        if not level:
            continue
        bold = _BOLD_LINE.match(line)
        if bold:
            category = _label(bold.group(1))
            continue
        for alt in _BADGE.findall(line):
            name = (alt[0] or alt[1]).strip()
            if name and name not in groups.setdefault(category, []):
                groups[category].append(name)
    return [{"category": c, "skills": names} for c, names in groups.items() if names]


def parse_projects(markdown: str) -> List[Dict[str, Any]]:
    """Table rows whose first cell is a link, grouped by the heading or bold line above them.

    Returns ``[{"category": str, "projects": [{"name", "url", "description"}]}]``.
    """
    groups: Dict[str, List[Dict[str, str]]] = {}
    category = ""
    for line in markdown.splitlines():
        line = line.strip()
        heading = _HEADING.match(line) or _BOLD_LINE.match(line)
        if heading:
            category = _label(heading.groups()[-1])
            continue
        row = _PROJECT_ROW.match(line)
        if row:
            name, url, description = (g.replace("*", "").strip() for g in row.groups())
            groups.setdefault(category, []).append(
                {"name": name, "url": url, "description": description}
            )
    return [{"category": c, "projects": ps} for c, ps in groups.items()]


async def fetch_readme(github: str) -> str:
    """The Markdown of the profile README of a GitHub username or profile URL."""
    user = github_username(github)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
        # raw.githubusercontent.com has no 60-requests-an-hour cap, unlike the API.
        raw = f"https://raw.githubusercontent.com/{user}/{user}/HEAD/README.md"
        async with session.get(raw) as r:
            if r.status == 200:
                return await r.text()
        # The API finds the README whatever its file name (readme.md, README.rst...).
        api = f"https://api.github.com/repos/{user}/{user}/readme"
        async with session.get(api, headers={"Accept": "application/vnd.github.raw"}) as r:
            r.raise_for_status()
            return await r.text()
