"""Themeable PDF and HTML CVs from LinkedIn profile data.

Library use::

    import asyncio
    from linkedin_cv import CVOptions, build_cv

    path = asyncio.run(
        build_cv(
            profile,  # parsed profile dict, see examples/sample_profile.json
            theme="minimal",
            output_file="cv.pdf",
            options=CVOptions(contact={"email": "me@example.com", "github": "me"}),
        )
    )
"""

from importlib.metadata import PackageNotFoundError, version

from linkedin_cv.pdf.builder import build_cv
from linkedin_cv.pdf.template_manager import PALETTES, CVOptions, discover_themes

try:
    __version__ = version("linkedin-cv")
except PackageNotFoundError:  # a source checkout that was never installed
    __version__ = "0+unknown"

__all__ = ["PALETTES", "CVOptions", "__version__", "build_cv", "discover_themes"]
