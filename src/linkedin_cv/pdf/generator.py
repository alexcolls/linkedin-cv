"""PDF generation using WeasyPrint and the shared theme renderer."""

from pathlib import Path
from typing import Any, Dict, Optional

from jinja2 import Template
from weasyprint import HTML

from linkedin_cv.exceptions import PDFGenerationError
from linkedin_cv.pdf.template_manager import (
    CVOptions,
    TemplateManager,
    blank_none,
    build_context,
)


class PDFGenerator:
    """Generates PDF CVs from profile data."""

    def __init__(
        self,
        template_path: Optional[str] = None,
        theme: str = "modern",
        custom_colors: Optional[Dict[str, str]] = None,
        options: Optional[CVOptions] = None,
    ):
        """
        Args:
            template_path: Custom Jinja2 HTML template; bypasses themes when given.
            theme: Built-in theme name.
            custom_colors: Colour overrides (``primary``/``secondary``/``accent``).
            options: Presentation options (photo, contact, sections, page size...).
        """
        self.template_path = template_path
        self.theme = theme
        self.custom_colors = custom_colors
        self.options = options
        self.template_manager = TemplateManager()

    def render_html(self, profile_data: Dict[str, Any]) -> str:
        """Render the CV to a standalone HTML document."""
        if self.template_path:
            source = Path(self.template_path).read_text(encoding="utf-8")
            context = build_context(profile_data, self.options or CVOptions())
            return Template(source, autoescape=True, finalize=blank_none).render(**context)
        return self.template_manager.render_template(
            self.theme, profile_data, options=self.options, custom_colors=self.custom_colors
        )

    def generate(self, profile_data: Dict[str, Any], output_path: str) -> None:
        """Render and write the PDF.

        Raises:
            PDFGenerationError: If rendering or writing fails.
        """
        try:
            html = self.render_html(profile_data)
            base_url = str(self.template_manager.templates_dir / self.theme) + "/"
            HTML(string=html, base_url=base_url).write_pdf(output_path)
        except Exception as e:
            raise PDFGenerationError(
                f"Failed to generate PDF: {e}",
                context={"output_path": output_path, "theme": self.theme},
            ) from e

    def validate_template(self, template_path: str) -> bool:
        """Return True if the file parses as a Jinja2 template."""
        try:
            Template(Path(template_path).read_text(encoding="utf-8"))
            return True
        except Exception:
            return False
