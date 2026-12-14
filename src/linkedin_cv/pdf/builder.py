"""The single pipeline from parsed profile data to a CV file on disk."""

import asyncio
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from linkedin_cv.github import fetch_readme, parse_projects, parse_tech_stack
from linkedin_cv.pdf.generator import PDFGenerator
from linkedin_cv.pdf.template_manager import CVOptions, contact_items
from linkedin_cv.utils.image_processor import ImageProcessor
from linkedin_cv.utils.qr_generator import QRGenerator
from linkedin_cv.utils.structured_logger import get_logger

logger = get_logger(__name__)

_PLACEHOLDER_USERNAMES = {"", "linkedin-profile", "profile"}


def resolve_username(profile_data: Dict[str, Any], profile_url: Optional[str] = None) -> str:
    """Pick a filesystem-safe username from the data or the profile URL."""
    username = profile_data.get("username") or ""
    if username in _PLACEHOLDER_USERNAMES:
        match = re.search(r"linkedin\.com/in/([^/?#]+)", profile_url or "")
        username = match.group(1) if match else "cv"
    # Scraped values reach the filesystem: never let them traverse directories.
    return re.sub(r"[^\w.-]", "_", username).strip(".") or "cv"


async def add_logos(data: Dict[str, Any]) -> None:
    """Embed company and school logos (scraped as ``logo_url``) as ``logo`` data URIs.

    Entries are copied, never mutated in place. Each URL is fetched once; a logo
    that cannot be fetched is left out and the theme falls back to initials.
    """
    entries = []
    for key in ("experience", "education"):
        if data.get(key):
            data[key] = [dict(e) if isinstance(e, dict) else e for e in data[key]]
            entries += [e for e in data[key] if isinstance(e, dict)]
    # Scraped data: only fetch web images, never a local path.
    urls = list(
        dict.fromkeys(
            e["logo_url"] for e in entries if str(e.get("logo_url")).startswith("https://")
        )
    )
    processor = ImageProcessor(max_size=100)
    fetched = await asyncio.gather(*(processor.process(u) for u in urls), return_exceptions=True)
    logos = {}
    for url, result in zip(urls, fetched, strict=True):
        if isinstance(result, BaseException):
            logger.warning("logo_unavailable", source=url, error=str(result))
        else:
            logos[url] = result
    for e in entries:
        if not e.get("logo"):
            e["logo"] = logos.get(e.get("logo_url"))


async def build_cv(
    profile_data: Dict[str, Any],
    output_dir: Optional[Path] = None,
    *,
    theme: str = "modern",
    output_format: str = "pdf",
    options: Optional[CVOptions] = None,
    template_path: Optional[str] = None,
    profile_url: Optional[str] = None,
    output_file: Optional[Path] = None,
) -> Path:
    """Fetch the photo, logos and GitHub README extras, add the QR codes, render and write the CV.

    Args:
        output_dir: Folder for ``<username>/<username>_<theme>_<timestamp>.<ext>``.
        output_file: Exact path to write instead (its folder is created); the
            format still comes from ``output_format``.

    Returns:
        Path of the written file.

    Raises:
        ValueError: If neither output_dir nor output_file is given, or a photo passed
            explicitly with ``options.photo`` cannot be loaded.
        PDFGenerationError: If rendering fails.
    """
    if output_dir is None and output_file is None:
        raise ValueError("build_cv needs output_dir or output_file")
    options = options or CVOptions()
    data = dict(profile_data)

    url = (
        profile_url
        or data.get("linkedin_url")
        or data.get("profile_url")
        or (data.get("_metadata") or {}).get("profile_url")
    )
    if url:
        data.setdefault("linkedin_url", url)
        data.setdefault("profile_url", url)

    photo = options.photo or data.get("profile_picture_url")
    if options.show_photo and photo and (options.photo or not data.get("profile_image_data")):
        try:
            data["profile_image_data"] = await ImageProcessor().process(photo)
        except Exception as e:
            if options.photo:  # the user asked for this exact photo: fail loudly
                raise ValueError(f"Could not load photo '{photo}': {e}") from e
            logger.warning("photo_unavailable", source=photo, error=str(e))

    await add_logos(data)

    github = {**(data.get("contact_info") or {}), **options.contact}.get("github") or ""
    if options.github_stack or options.github_projects:
        try:
            readme = await fetch_readme(github)
        except Exception as e:  # a missing README must not cost the user their CV
            logger.warning("github_readme_unavailable", github=github, error=str(e))
            readme = ""
        if options.github_stack:
            data["tech_stack"] = parse_tech_stack(readme)
        if options.github_projects:
            # One entry per project: LinkedIn's own first, then the README's first mention
            # ("Kalipso" the app and "kalipso" the repo are the same project).
            def key(name):
                return re.sub(r"\W", "", (name or "").casefold())

            known = {key(p.get("name")) for p in data.get("projects") or [] if isinstance(p, dict)}
            groups = []
            for group in parse_projects(readme):
                fresh = []
                for p in group["projects"]:
                    if key(p["name"]) not in known:
                        known.add(key(p["name"]))
                        fresh.append(p)
                if fresh:
                    groups.append({**group, "projects": fresh})
            data["github_projects"] = groups

    if options.qr_code:
        targets = [("LinkedIn", url)] if url else []
        targets += [(i["label"], i["href"]) for i in contact_items({"github": github})]
        qr = QRGenerator(box_size=10, border=1)
        data["qr_codes"] = [
            {"label": lb, "url": href, "image": qr.generate(href)} for lb, href in targets
        ]
        if url and not data.get("qr_code"):
            data["qr_code"] = data["qr_codes"][0]["image"]

    ext = "html" if output_format.lower() == "html" else "pdf"
    if output_file is not None:
        output_file = Path(output_file)
    else:
        username = resolve_username(data, url)
        stamp = f"{datetime.now():%Y%m%d_%H%M%S}"
        output_file = Path(output_dir) / username / f"{username}_{theme}_{stamp}.{ext}"
    output_file.parent.mkdir(parents=True, exist_ok=True)

    generator = PDFGenerator(template_path=template_path, theme=theme, options=options)
    if ext == "html":
        output_file.write_text(generator.render_html(data), encoding="utf-8")
    else:
        generator.generate(data, str(output_file))
    logger.info("cv_written", path=str(output_file), theme=theme, format=ext)
    return output_file
