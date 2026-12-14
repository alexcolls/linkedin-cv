#!/usr/bin/env python3
"""Regenerate docs/themes/<theme>.png (first page of each theme) for the README.

Needs `pdftoppm` (poppler-utils). Usage: poetry run python scripts/render_previews.py
"""

import base64
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.pdf.generator import PDFGenerator  # noqa: E402
from src.pdf.template_manager import CVOptions, discover_themes  # noqa: E402
from src.utils.qr_generator import QRGenerator  # noqa: E402

out_dir = ROOT / "docs" / "themes"
out_dir.mkdir(parents=True, exist_ok=True)

data = json.loads((ROOT / "examples" / "sample_profile.json").read_text())
avatar = base64.b64encode((ROOT / "examples" / "avatar.jpg").read_bytes()).decode()
data["profile_image_data"] = f"data:image/jpeg;base64,{avatar}"
data["linkedin_url"] = "https://www.linkedin.com/in/avery-quinn/"
data["qr_code"] = QRGenerator().generate(data["linkedin_url"])

with tempfile.TemporaryDirectory() as tmp:
    for theme in discover_themes():
        pdf = Path(tmp) / f"{theme}.pdf"
        PDFGenerator(theme=theme, options=CVOptions(contact={"github": "averyq"})).generate(
            data, str(pdf)
        )
        subprocess.run(
            [
                "pdftoppm",
                "-png",
                "-r",
                "60",
                "-f",
                "1",
                "-l",
                "1",
                "-singlefile",
                pdf,
                Path(tmp) / theme,
            ],
            check=True,
        )
        image = Image.open(Path(tmp) / f"{theme}.png").convert("RGB")
        image.quantize(colors=128, method=Image.Quantize.MEDIANCUT).save(
            out_dir / f"{theme}.png", optimize=True
        )
        print(f"docs/themes/{theme}.png")
