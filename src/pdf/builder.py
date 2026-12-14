"""The single pipeline from parsed profile data to a CV file on disk."""

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from src.pdf.generator import PDFGenerator
from src.pdf.template_manager import CVOptions
from src.utils.image_processor import ImageProcessor
from src.utils.qr_generator import QRGenerator
from src.utils.structured_logger import get_logger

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


async def build_cv(
    profile_data: Dict[str, Any],
    output_dir: Path,
    *,
    theme: str = "modern",
    output_format: str = "pdf",
    options: Optional[CVOptions] = None,
    template_path: Optional[str] = None,
    profile_url: Optional[str] = None,
) -> Path:
    """Fetch the photo, add the QR code, render and write the CV.

    Returns:
        Path of the written file (``<output_dir>/<username>/<username>_<timestamp>.<ext>``).

    Raises:
        ValueError: If a photo passed explicitly with ``options.photo`` cannot be loaded.
        PDFGenerationError: If rendering fails.
    """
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

    if options.qr_code and url and not data.get("qr_code"):
        data["qr_code"] = QRGenerator(box_size=10, border=1).generate(url)

    username = resolve_username(data, url)
    user_dir = Path(output_dir) / username
    user_dir.mkdir(parents=True, exist_ok=True)
    ext = "html" if output_format.lower() == "html" else "pdf"
    output_file = user_dir / f"{username}_{theme}_{datetime.now():%Y%m%d_%H%M%S}.{ext}"

    generator = PDFGenerator(template_path=template_path, theme=theme, options=options)
    if ext == "html":
        output_file.write_text(generator.render_html(data), encoding="utf-8")
    else:
        generator.generate(data, str(output_file))
    logger.info("cv_written", path=str(output_file), theme=theme, format=ext)
    return output_file
