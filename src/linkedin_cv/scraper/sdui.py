"""Parser for LinkedIn's server-driven UI (SDUI) profile pages (2025+).

The SDUI markup uses generated class names, so nothing here relies on classes.
It keys off the few stable hooks LinkedIn ships: ``componentkey`` attributes on
cards and list entries, ``data-testid="expandable-text-box"`` on long text, and
the order of the text lines inside each entry (title, subtitle, dates, place).
"""

import html
import re
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup, Tag

ENTRY = '[componentkey^="entity-collection-item"]'
TEXT_BOX = '[data-testid="expandable-text-box"]'
EMPLOYMENT_TYPES = {
    "full-time",
    "part-time",
    "contract",
    "freelance",
    "internship",
    "self-employed",
    "seasonal",
    "apprenticeship",
    "temporary",
}
_YEAR = r"\b(?:19|20)\d{2}\b"
DATE_RE = re.compile(rf"{_YEAR}|\bPresent\b")
SPAN_RE = re.compile(r"^\d+\s+(?:yrs?|mos?)\b")  # "1 yr 5 mos" (group total)
ENDORSE_RE = re.compile(r"(\d[\d,]*)\s+endorsements?", re.I)


def is_sdui(soup: BeautifulSoup) -> bool:
    return soup.select_one('[componentkey^="com.linkedin.sdui"], ' + ENTRY) is not None


def _text_box(el: Tag) -> Optional[str]:
    box = el.select_one(TEXT_BOX)
    if not box:
        return None
    box = BeautifulSoup(str(box), "lxml")  # don't mutate the caller's tree
    for br in box.find_all("br"):
        br.replace_with("\n")
    for button in box.select('[data-testid="expandable-text-button"]'):
        button.decompose()
    text = re.sub(r"[ \t]+\n", "\n", box.get_text()).strip()
    return text or None


def _lines(el: Tag, skip_roles: bool = False) -> List[str]:
    """Header text lines of an entry: no media attachments, descriptions or nested roles."""

    def keep(t: Tag) -> bool:
        if t.find(["p", "span"]) or t.find_parent(attrs={"data-testid": "expandable-text-box"}):
            return False
        if t.get("data-testid") == "expandable-text-box":
            return False
        link = t.find_parent("a")
        if link and (  # media / link attachment, not the entry itself
            link.find(["img", "figure", "video"]) or "linkedin.com" not in link.get("href", "")
        ):
            return False
        return not (skip_roles and t.find_parent("li") and el.select_one("li"))

    tags = [t for t in el.find_all("p") if keep(t)]
    if not tags:  # some sections (skills) use spans only
        tags = [t for t in el.find_all("span") if keep(t)]
    out: List[str] = []
    for t in tags:
        text = t.get_text(" ", strip=True)
        if text and text != "·" and text not in out:
            out.append(text)
    return out


def _date_line(lines: List[str]) -> Optional[str]:
    return next((x for x in lines if DATE_RE.search(x) and not SPAN_RE.match(x)), None)


def _entries(soup: BeautifulSoup) -> List[Tag]:
    return soup.select(ENTRY)


def _logo(entry: Tag) -> Optional[str]:
    """The company or school logo; LinkedIn serves both as ``company-logo_*`` images."""
    img = entry.find("img", src=lambda src: src and "company-logo" in src)
    return img["src"] if img else None


def _split_type(line: str) -> tuple:
    """'Aurea · Full-time' -> ('Aurea', 'Full-time'); 'Full-time' -> ('', 'Full-time')."""
    parts = [p.strip() for p in line.split("·")]
    kind = next((p for p in parts if p.lower() in EMPLOYMENT_TYPES), None)
    rest = " · ".join(p for p in parts if p != kind)
    return rest, kind


def _role(lines: List[str], description: Optional[str], company: str = "") -> Dict[str, Any]:
    title, rest = lines[0], lines[1:]
    dates = _date_line(rest)
    kind = None
    if rest and rest[0] != dates:
        name, kind = _split_type(rest[0])
        company = company or name
    after = rest[rest.index(dates) + 1 :] if dates in rest else []
    return {
        "title": title,
        "company": f"{company} · {kind}" if kind and company else company,
        "employment_type": kind,
        "duration": dates,
        "location": after[0] if after else None,
        "description": description,
    }


def parse_experience(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    jobs = []
    for entry in _entries(soup):
        roles = entry.select("ul > li")
        if roles:  # several positions at one company
            header = _lines(entry, skip_roles=True)
            company = header[0] if header else ""
            kind, place = None, None
            for line in header[1:]:  # "Full-time · 1 yr 6 mos", "Madrid · Remote"
                rest, k = _split_type(line)
                kind = kind or k
                if rest and not SPAN_RE.match(rest):
                    place = place or rest
            for li in roles:
                lines = _lines(li)
                if lines:
                    job = _role(lines, _text_box(li), company)
                    if kind and not job["employment_type"]:
                        job.update(employment_type=kind, company=f"{company} · {kind}")
                    job["location"] = job["location"] or place
                    job["logo_url"] = _logo(entry)
                    jobs.append(job)
        else:
            lines = _lines(entry)
            if lines:
                jobs.append({**_role(lines, _text_box(entry)), "logo_url": _logo(entry)})
    return jobs


def parse_education(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    out = []
    for entry in _entries(soup):
        lines = _lines(entry)
        if not lines:
            continue
        dates = _date_line(lines[1:])
        degree_line = next((x for x in lines[1:] if x != dates), None)
        degree, _, field = (degree_line or "").partition(", ")
        grade = next((x for x in lines if x.lower().startswith("grade")), None)
        out.append(
            {
                "institution": lines[0],
                "degree": degree or None,
                "field": field or None,
                "duration": dates,
                "grade": grade.split(":", 1)[-1].strip() if grade else None,
                "description": _text_box(entry),
                "logo_url": _logo(entry),
            }
        )
    return out


def parse_skills(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    out = []
    for entry in _entries(soup):
        lines = _lines(entry)
        if not lines:
            continue
        endorsed = next((ENDORSE_RE.search(x) for x in lines if ENDORSE_RE.search(x)), None)
        out.append(
            {
                "name": lines[0],
                "endorsements": int(endorsed.group(1).replace(",", "")) if endorsed else 0,
            }
        )
    return out


def parse_languages(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    return [
        {"name": lines[0], "proficiency": lines[1] if len(lines) > 1 else None}
        for lines in (_lines(e) for e in _entries(soup))
        if lines
    ]


def _titled(soup: BeautifulSoup, title: str, sub: str) -> List[Dict[str, Any]]:
    """Generic 'title / subtitle / date / description' entries."""
    out = []
    for entry in _entries(soup):
        lines = _lines(entry)
        if not lines:
            continue
        dates = _date_line(lines[1:])
        subtitle = next((x for x in lines[1:] if x != dates), None)
        link = next(
            (
                a["href"]
                for a in entry.find_all("a", href=True)
                if a["href"].startswith("http") and "linkedin.com" not in a["href"]
            ),
            None,
        )
        out.append(
            {
                title: lines[0],
                sub: subtitle,
                "date": dates,
                "duration": dates,
                "description": _text_box(entry),
                "url": link,
                "credential_id": next(
                    (x.split("Credential ID", 1)[1].strip() for x in lines if "Credential ID" in x),
                    None,
                ),
            }
        )
    return out


SECTIONS = {
    "experience": parse_experience,
    "education": parse_education,
    "skills": parse_skills,
    "languages": parse_languages,
    "certifications": lambda s: _titled(s, "name", "issuer"),
    "projects": lambda s: _titled(s, "name", "subtitle"),
    "volunteer": lambda s: _titled(s, "role", "organization"),
    "publications": lambda s: _titled(s, "title", "publisher"),
    "honors": lambda s: _titled(s, "title", "issuer"),
    "courses": lambda s: _titled(s, "name", "number"),
}


def parse_section(soup: BeautifulSoup, section: str) -> List[Dict[str, Any]]:
    parse = SECTIONS.get(section)
    return parse(soup) if parse else []


def parse_profile(soup: BeautifulSoup) -> Dict[str, Any]:
    """Top card (name, headline, location, photo, stats) and About from the main page."""
    main = soup.find("main") or soup
    card = main.select_one('[componentkey^="com.linkedin.sdui.profile.card"]') or main
    heading = card.find(["h1", "h2"])
    name = heading.get_text(" ", strip=True) if heading else None

    lines = [
        t.get_text(" ", strip=True)
        for t in card.find_all("p")
        if not t.find("p") and t.get_text(strip=True) not in ("", "·")
    ]
    headline = lines[0] if lines else None
    location = None
    if "Contact info" in lines:
        before = lines[: lines.index("Contact info")]
        location = before[-1] if len(before) > 1 else None
    stats = {}
    for line in lines:
        m = re.match(r"([\d,.+K]+)\s+(connections|followers)", line)
        if m:
            stats[m.group(2)] = m.group(1)

    photo = next(
        (
            img["src"]
            for img in card.find_all("img", src=True)
            if "profile-displayphoto" in img["src"]
        ),
        None,
    )
    if photo:  # the card shows 100px; the page also references larger signed variants
        media_id = photo.split("/v2/", 1)[-1].split("/", 1)[0]
        variants = re.findall(
            rf'https://media\.licdn\.com/dms/image/v2/{re.escape(media_id)}/profile-displayphoto[^"\'\s\\]+',
            str(soup),
        )
        size = lambda u: int(m.group(1)) if (m := re.search(r"_(\d+)_\d+/", u)) else 0  # noqa: E731
        photo = html.unescape(max(variants + [photo], key=size))

    about = None
    for h2 in main.find_all("h2"):
        if h2.get_text(strip=True) == "About":
            section = h2.find_parent("section") or h2.parent
            about = _text_box(section) if section else None
            break

    return {
        "name": name,
        "headline": headline,
        "location": location,
        "profile_picture_url": photo,
        "about": about,
        "stats": stats,
    }
