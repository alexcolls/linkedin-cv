"""Read a developer's tech stack from their GitHub profile README (github.com/<user>/<user>)."""

import re
from typing import Dict, List, Union

import aiohttp

TechStack = List[Dict[str, Union[str, List[str]]]]  # [{"category": str, "skills": [str]}]

_USER = re.compile(
    r"^(?:https?://)?(?:www\.)?(?:github\.com/)?([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/?$"
)
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_STACK_TITLE = re.compile(r"tech|stack|skills|tools|languages", re.I)
_BOLD_LINE = re.compile(r"^\*\*(.+?)\*\*:?\s*$")
_BADGE = re.compile(r'!\[([^\]]+)\]\(|<img\b[^>]*?\balt="([^"]+)"', re.I)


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


async def fetch_tech_stack(github: str) -> TechStack:
    """Download and parse the profile README of a GitHub username or profile URL."""
    user = github_username(github)
    # The API finds the README whatever its file name; ".raw" returns the Markdown itself.
    url = f"https://api.github.com/repos/{user}/{user}/readme"
    headers = {"Accept": "application/vnd.github.raw"}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as r:
            r.raise_for_status()
            return parse_tech_stack(await r.text())
