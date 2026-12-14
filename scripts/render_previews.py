#!/usr/bin/env python3
"""Regenerate docs/themes/<theme>.png, the README gallery, from the example CVs.

Takes the first page of every examples/alex-colls-outumuro/with-photo/cv_<theme>.pdf.
Rebuild those PDFs first when a theme changes (README, "Examples").
Needs `pdftoppm` (poppler-utils). Usage: uv run python scripts/render_previews.py
"""

import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "examples" / "alex-colls-outumuro" / "with-photo"
OUT = ROOT / "docs" / "themes"
OUT.mkdir(parents=True, exist_ok=True)

with tempfile.TemporaryDirectory() as tmp:
    for pdf in sorted(SOURCE.glob("cv_*.pdf")):
        theme = pdf.stem.removeprefix("cv_")
        png = Path(tmp) / theme
        subprocess.run(
            ["pdftoppm", "-png", "-r", "60", "-f", "1", "-l", "1", "-singlefile", pdf, png],
            check=True,
        )
        image = Image.open(f"{png}.png").convert("RGB")
        image.quantize(colors=128, method=Image.Quantize.MEDIANCUT).save(
            OUT / f"{theme}.png", optimize=True
        )
        print(f"docs/themes/{theme}.png")
