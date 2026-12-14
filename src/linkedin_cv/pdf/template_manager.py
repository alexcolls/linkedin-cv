"""Theme discovery and HTML rendering for CVs.

A theme is a folder in ``templates/`` containing ``cv_template.html``,
``style.css`` and ``theme.json`` (``{"description": "..."}``). Folders starting
with ``_`` hold shared partials and are not themes. Dropping a new folder in is
all it takes to add a theme.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

TEMPLATES_DIR = Path(__file__).parent / "templates"

# Option key -> CSS custom property every theme reads.
COLOR_VARS = {
    "primary": "--primary-color",
    "secondary": "--secondary-color",
    "accent": "--accent-color",
}

# Named colour sets that work on top of any theme.
PALETTES: Dict[str, Dict[str, str]] = {
    "ocean": {"primary": "#0369a1", "secondary": "#38bdf8", "accent": "#f97316"},
    "forest": {"primary": "#166534", "secondary": "#4ade80", "accent": "#ca8a04"},
    "sunset": {"primary": "#c2410c", "secondary": "#fb923c", "accent": "#7c3aed"},
    "royal": {"primary": "#4338ca", "secondary": "#818cf8", "accent": "#db2777"},
    "rose": {"primary": "#be123c", "secondary": "#fb7185", "accent": "#0f766e"},
    "graphite": {"primary": "#1f2937", "secondary": "#6b7280", "accent": "#2563eb"},
}

SECTIONS = (
    "about",
    "experience",
    "education",
    "skills",
    "tech_stack",
    "languages",
    "certifications",
    "projects",
    "volunteer",
    "publications",
    "honors",
    "courses",
)

PHOTO_SHAPES = ("circle", "rounded", "square")
PAGE_SIZES = ("A4", "Letter", "Legal")

# (key, label, href prefix used when the value is not already a URL)
CONTACT_FIELDS = (
    ("email", "Email", "mailto:"),
    ("phone", "Phone", "tel:"),
    ("website", "Website", "https://"),
    ("linkedin", "LinkedIn", "https://www.linkedin.com/in/"),
    ("github", "GitHub", "https://github.com/"),
)

# The words themes print, each replaceable through a profile's "labels" to write a
# CV in another language (its "lang" goes on <html>). Every theme keeps its own
# English wording, e.g. "Professional Experience", for the labels left out.
LABEL_KEYS = (
    *SECTIONS,
    "github_projects",
    "contact",
    *(key for key, _, _ in CONTACT_FIELDS),  # the contact labels, e.g. "Email"
    "job_skills",  # before a role's skills
    "grade",
    "activities",
    "credential_id",
    "verification",
    "qr",  # caption under a QR code; %s becomes the site, e.g. "LinkedIn"
    "cv",  # in the document title
)


def blank_none(value: Any) -> Any:
    """Print a missing value as nothing, never as "None"."""
    return "" if value is None else value


@dataclass
class Theme:
    """A discovered theme folder."""

    name: str
    description: str
    path: Path
    # WeasyPrint's SVG renderer ignores inherited CSS colour, so icons need an explicit one.
    icon_color: str = "currentColor"


@dataclass
class CVOptions:
    """Presentation options shared by the PDF and HTML outputs."""

    colors: Dict[str, str] = field(default_factory=dict)
    palette: Optional[str] = None
    photo: Optional[str] = None  # path or URL replacing the scraped photo
    show_photo: bool = True
    photo_shape: Optional[str] = None  # None keeps the theme's own shape
    profile: Dict[str, str] = field(default_factory=dict)  # name/headline/location/about
    contact: Dict[str, str] = field(default_factory=dict)  # see CONTACT_FIELDS
    links: List[Tuple[str, str]] = field(default_factory=list)  # extra (label, url)
    hide_sections: Set[str] = field(default_factory=set)
    page_size: str = "A4"
    qr_code: bool = True
    github_stack: bool = False  # tech stack from the GitHub profile README
    github_projects: bool = False  # projects from the GitHub profile README's tables

    def __post_init__(self) -> None:
        if self.palette and self.palette not in PALETTES:
            raise ValueError(
                f"Unknown palette '{self.palette}'. Choose from: {', '.join(PALETTES)}"
            )
        if self.photo_shape and self.photo_shape not in PHOTO_SHAPES:
            raise ValueError(f"Unknown photo shape '{self.photo_shape}'")
        if self.page_size not in PAGE_SIZES:
            raise ValueError(f"Unknown page size '{self.page_size}'")
        unknown = set(self.hide_sections) - set(SECTIONS)
        if unknown:
            raise ValueError(f"Unknown section(s): {', '.join(sorted(unknown))}")

    def resolved_colors(self) -> Dict[str, str]:
        """Palette colours, with explicit colours taking precedence."""
        return {**PALETTES.get(self.palette or "", {}), **self.colors}


def discover_themes(templates_dir: Path = TEMPLATES_DIR) -> Dict[str, Theme]:
    """Return every valid theme folder, sorted by name."""
    themes = {}
    for path in sorted(templates_dir.iterdir()):
        if path.name.startswith("_") or not (path / "cv_template.html").exists():
            continue
        meta_file = path / "theme.json"
        meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}
        themes[path.name] = Theme(
            path.name, meta.get("description", ""), path, meta.get("icon_color", "currentColor")
        )
    return themes


def _display_url(url: str) -> str:
    return re.sub(r"^(https?://)?(www\.)?", "", url).rstrip("/")


def contact_items(
    contact: Dict[str, Any], links: List[Tuple[str, str]] = ()
) -> List[Dict[str, str]]:
    """Normalise contact data into ``{kind, label, value, href}`` items for templates."""
    items = []
    for key, label, prefix in CONTACT_FIELDS:
        value = (contact.get(key) or "").strip()
        if not value:
            continue
        if key in ("email", "phone"):
            href = prefix + (value.replace(" ", "") if key == "phone" else value)
            display = value
        else:
            href = (
                value if value.startswith(("http://", "https://")) else prefix + value.lstrip("/")
            )
            display = _display_url(href)
        items.append({"kind": key, "label": label, "value": display, "href": href})
    for label, url in links:
        # Only web links: a "javascript:" href would run in the exported HTML.
        href = url if url.startswith(("http://", "https://")) else "https://" + url.split("://")[-1]
        items.append({"kind": "link", "label": label, "value": _display_url(href), "href": href})
    return items


# Decorative emoji (✨ 🔥 ⚒️) are LinkedIn flair, not CV content.
_EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\u2b00-\u2bff\ufe0f\u200d]+ ?")
_SAME_YEAR = re.compile(r"^((?:19|20)\d{2})\s*[–-]\s*\1$")  # "2022 – 2022"


def _tidy(text: Any) -> Any:
    if not isinstance(text, str):
        return text
    text = _EMOJI.sub("", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"[ \t]*·[ \t]*$", "", text, flags=re.M)  # bullet dangling at line end
    # LinkedIn lists are often blank-line separated; keep paragraphs apart, lists tight.
    text = re.sub(r"\n[ \t]*\n(?=[ \t]*(?:[-•·*–]|\d+[.)])[ \t])", "\n", text)
    return _SAME_YEAR.sub(r"\1", text.strip())


def _tidy_content(ctx: Dict[str, Any]) -> None:
    """Make scraped LinkedIn text read like a CV."""
    for key in ("headline", "about"):
        ctx[key] = _tidy(ctx.get(key))
    if ctx.get("skills"):  # "Rust (Programming Language)" -> "Rust"
        ctx["skills"] = [
            {**s, "name": re.sub(r"\s*\(Programming Language\)", "", s.get("name") or "").strip()}
            if isinstance(s, dict)
            else s
            for s in ctx["skills"]
        ]
    for section in ("experience", "education", "projects", "volunteer", "publications", "honors"):
        items = ctx.get(section)
        if not items:
            continue
        cleaned = []
        for item in items:
            item = {k: _tidy(v) for k, v in item.items()} if isinstance(item, dict) else item
            if section == "experience" and isinstance(item, dict):
                # Full-time is the default a reader assumes; keep Contract, Part-time, ...
                kind = item.get("employment_type")
                if kind and kind.lower() == "full-time":
                    kind = None
                name = (item.get("company") or "").split("·")[0].strip()
                item["employment_type"] = kind
                item["company"] = f"{name} · {kind}" if kind and name else name
            cleaned.append(item)
        ctx[section] = cleaned


def build_context(profile_data: Dict[str, Any], options: CVOptions) -> Dict[str, Any]:
    """Apply options to scraped profile data and derive template helpers."""
    ctx = dict(profile_data)
    ctx.update({k: v for k, v in options.profile.items() if v})

    labels = {k: v for k, v in (ctx.get("labels") or {}).items() if v}
    unknown = set(labels) - set(LABEL_KEYS)
    if unknown:
        raise ValueError(
            f"Unknown label(s): {', '.join(sorted(unknown))}. Choose from: {', '.join(LABEL_KEYS)}"
        )
    ctx["labels"] = labels
    ctx["label"] = labels.get  # label(key, the theme's own wording)

    contact = dict(ctx.get("contact_info") or {})
    contact.update({k: v for k, v in options.contact.items() if v})
    if not contact.get("linkedin") and ctx.get("linkedin_url"):
        contact["linkedin"] = ctx["linkedin_url"]
    ctx["contact_info"] = contact
    ctx["contact_items"] = [
        {**item, "label": labels.get(item["kind"], item["label"])}
        for item in contact_items(contact, options.links)
    ]

    for section in options.hide_sections:
        ctx[section] = None
    if not options.show_photo:
        ctx["profile_image_data"] = None
    if not ctx.get("qr_codes") and ctx.get("qr_code"):
        url = ctx.get("linkedin_url") or ctx.get("profile_url")
        ctx["qr_codes"] = [{"label": "LinkedIn", "url": url, "image": ctx["qr_code"]}]
    if not options.qr_code:
        ctx["qr_code"] = None
        ctx["qr_codes"] = []

    _tidy_content(ctx)

    # Templates read certifications with parser keys; accept the older aliases too.
    ctx["certifications"] = [
        {
            **c,
            "issuer": c.get("issuer") or c.get("issuing_organization"),
            "date": c.get("date") or c.get("issue_date"),
            "url": c.get("url") or c.get("credential_url"),
        }
        for c in (ctx.get("certifications") or [])
    ]
    ctx["photo_shape"] = options.photo_shape
    return ctx


def override_css(options: CVOptions) -> str:
    """CSS appended after the theme stylesheet so options win the cascade."""
    rules = [f"@page {{ size: {options.page_size}; }}"]
    colors = options.resolved_colors()
    if colors:
        decls = " ".join(f"{COLOR_VARS[k]}: {v};" for k, v in colors.items() if k in COLOR_VARS)
        rules.append(f":root {{ {decls} }}")
    return "\n".join(rules)


class TemplateManager:
    """Discovers themes and renders them to standalone HTML."""

    def __init__(self, templates_dir: Optional[Path] = None):
        self.templates_dir = Path(templates_dir or TEMPLATES_DIR)
        self.env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=select_autoescape(["html", "xml"]),
            finalize=blank_none,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    @property
    def themes(self) -> Dict[str, Theme]:
        return discover_themes(self.templates_dir)

    def get_available_themes(self) -> List[str]:
        return list(self.themes)

    def validate_theme(self, theme: str) -> bool:
        return theme in self.themes

    def theme_css(self, theme: str, options: CVOptions) -> str:
        """Shared base CSS + theme CSS + option overrides, in cascade order."""
        parts = [
            self.templates_dir / "_partials" / "base.css",
            self.templates_dir / theme / "style.css",
        ]
        css = "\n".join(p.read_text(encoding="utf-8") for p in parts if p.exists())
        # @import is only valid before other rules, so hoist it after concatenating.
        imports = re.findall(r"^@import\s.*$", css, flags=re.M)
        css = re.sub(r"^@import\s.*\n?", "", css, flags=re.M)
        return "\n".join([*imports, css, override_css(options)])

    def render_template(
        self,
        theme: str,
        profile_data: Dict[str, Any],
        options: Optional[CVOptions] = None,
        custom_colors: Optional[Dict[str, str]] = None,
    ) -> str:
        """Render a theme to a self-contained HTML document (CSS inlined).

        Raises:
            ValueError: If the theme does not exist.
        """
        if not self.validate_theme(theme):
            raise ValueError(
                f"Invalid theme: '{theme}'. Available themes: {', '.join(self.get_available_themes())}"
            )
        options = options or CVOptions()
        if custom_colors:
            options.colors = {**options.colors, **custom_colors}

        context = build_context(profile_data, options)
        context["theme"] = theme
        context["icon_color"] = (
            options.resolved_colors().get("primary") or self.themes[theme].icon_color
        )
        context["theme_css"] = Markup(self.theme_css(theme, options))
        return self.env.get_template(f"{theme}/cv_template.html").render(context)
