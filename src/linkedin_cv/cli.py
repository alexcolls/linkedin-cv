"""Command-line interface for LinkedIn CV Generator."""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

import click
from dotenv import dotenv_values
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from linkedin_cv import __version__
from linkedin_cv.exceptions import LinkedInCVError
from linkedin_cv.pdf.builder import build_cv, resolve_username
from linkedin_cv.pdf.template_manager import (
    PAGE_SIZES,
    PALETTES,
    PHOTO_SHAPES,
    SECTIONS,
    CVOptions,
    discover_themes,
)
from linkedin_cv.scraper.linkedin_scraper import LinkedInScraper
from linkedin_cv.scraper.parser import ProfileParser
from linkedin_cv.security import SecurityValidator
from linkedin_cv.utils.structured_logger import (
    CorrelationContext,
    configure_structured_logging,
    get_logger,
)

console = Console()
logger = get_logger(__name__)


def display_banner():
    """Display the ASCII art banner."""
    banner_path = Path(__file__).parent / "assets" / "banner.txt"
    try:
        with open(banner_path, encoding="utf-8") as f:
            banner = f.read()
        console.print(banner, style="bold cyan")
    except FileNotFoundError:
        console.print("\n[bold cyan]LinkedIn CV Generator[/bold cyan]", justify="center")
        console.print("[cyan]📄 Professional CV Generator 📄[/cyan]\n", justify="center")


def normalize_profile_url(input_str: str) -> str:
    """Normalize profile input to full LinkedIn URL.

    Accepts:
    - Full URL: https://www.linkedin.com/in/username/
    - Username only: username

    Returns:
    - Full LinkedIn profile URL
    """
    input_str = input_str.strip().rstrip("/")

    # If it's already a full URL, return as-is
    if input_str.startswith("http://") or input_str.startswith("https://"):
        return input_str

    # If it contains linkedin.com, assume it's a partial URL without protocol
    if "linkedin.com" in input_str:
        if not input_str.startswith("http"):
            return f"https://{input_str}"
        return input_str

    # Otherwise, treat as username and construct full URL
    username = input_str.replace("@", "").strip()
    return f"https://www.linkedin.com/in/{username}/"


def _parse_links(values: Tuple[str, ...]) -> List[Tuple[str, str]]:
    """Turn ``LABEL=URL`` strings into (label, url) pairs."""
    links = []
    for value in values:
        label, sep, url = value.partition("=")
        if not sep or not label.strip() or not url.strip():
            raise click.BadParameter(f"expected LABEL=URL, got '{value}'", param_hint="--link")
        links.append((label.strip(), url.strip()))
    return links


def build_options(o: SimpleNamespace, validator: SecurityValidator) -> CVOptions:
    """Translate CLI flags into presentation options."""
    colors = {
        key: validator.validate_hex_color(value)
        for key, value in (
            ("primary", o.color_primary),
            ("secondary", o.color_secondary),
            ("accent", o.color_accent),
        )
        if value
    }
    return CVOptions(
        colors=colors,
        palette=o.palette,
        photo=o.photo,
        show_photo=not o.no_photo,
        photo_shape=o.photo_shape,
        profile={
            "name": o.name,
            "headline": o.headline,
            "location": o.location,
            "about": o.summary,
        },
        contact={
            "email": o.email,
            "phone": o.phone,
            "website": o.website,
            "github": o.github,
            "linkedin": o.linkedin,
        },
        links=_parse_links(o.link),
        hide_sections=set(o.hide),
        page_size=o.page_size,
        qr_code=o.add_qr_code,
        github_stack=o.github_stack,
        github_projects=o.github_projects,
    )


def print_themes() -> None:
    """Print available themes and palettes."""
    console.print("\n[bold cyan]Themes[/bold cyan]  (--theme NAME)\n")
    for theme in discover_themes().values():
        console.print(f"  [green]•[/green] [bold]{theme.name:<10}[/bold] {theme.description}")
    console.print("\n[bold cyan]Palettes[/bold cyan]  (--palette NAME, works with any theme)\n")
    for name, colors in PALETTES.items():
        swatch = " ".join(f"[{c}]■[/{c}]" for c in colors.values())
        console.print(f"  {swatch}  [bold]{name}[/bold]")
    console.print()


THEMES = list(discover_themes())


@click.command(context_settings={"help_option_names": ["-h", "--help"], "max_content_width": 100})
@click.argument("profile_url", type=str, required=False)
@click.option(
    "-o",
    "--output-dir",
    type=click.Path(file_okay=False),
    default="./output",
    show_default=True,
    help="Output directory.",
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["pdf", "html"], case_sensitive=False),
    default="pdf",
    show_default=True,
    help="Output format.",
)
# --- input sources
@click.option(
    "--from-json",
    type=click.Path(exists=True, dir_okay=False),
    help="Build the CV from a profile JSON file (no scraping).",
)
@click.option(
    "--html-file",
    type=click.Path(exists=True, dir_okay=False),
    help="Parse a saved LinkedIn profile HTML page instead of scraping.",
)
@click.option(
    "--json",
    "export_json",
    is_flag=True,
    help="Export the parsed profile to JSON instead of rendering a CV.",
)
# --- look & feel
@click.option(
    "--theme",
    type=click.Choice(THEMES, case_sensitive=False),
    default="modern",
    show_default=True,
    help="CV theme (see --list-themes).",
)
@click.option("--list-themes", is_flag=True, help="List themes and palettes, then exit.")
@click.version_option(__version__, prog_name="linkedin-cv", message="%(prog)s %(version)s")
@click.option(
    "--palette",
    type=click.Choice(list(PALETTES), case_sensitive=False),
    help="Colour palette applied on top of the theme.",
)
@click.option("--color-primary", help="Primary colour override, e.g. #2563eb.")
@click.option("--color-secondary", help="Secondary colour override.")
@click.option("--color-accent", help="Accent colour override.")
@click.option(
    "--page-size",
    type=click.Choice(list(PAGE_SIZES)),
    default="A4",
    show_default=True,
    help="PDF page size.",
)
@click.option(
    "--hide", multiple=True, type=click.Choice(list(SECTIONS)), help="Hide a section (repeatable)."
)
@click.option(
    "--add-qr-code/--no-qr-code",
    default=True,
    show_default=True,
    help="QR codes linking to the LinkedIn profile (and GitHub, with --github).",
)
@click.option(
    "-t",
    "--template",
    type=click.Path(exists=True, dir_okay=False),
    help="Custom Jinja2 HTML template instead of a theme.",
)
# --- profile picture
@click.option(
    "--photo", help="Profile picture to use: local file or URL (replaces the LinkedIn one)."
)
@click.option("--no-photo", is_flag=True, help="Leave the profile picture out.")
@click.option(
    "--photo-shape", type=click.Choice(list(PHOTO_SHAPES)), help="Override the theme's photo shape."
)
# --- identity & contact overrides
@click.option("--name", help="Override the displayed name.")
@click.option("--headline", help="Override the headline / job title.")
@click.option("--location", help="Override the location.")
@click.option("--summary", help="Override the About / summary text.")
@click.option("--email", help="Contact email.")
@click.option("--phone", help="Contact phone number.")
@click.option("--website", help="Personal website URL.")
@click.option("--github", help="GitHub username or URL (also adds a GitHub QR code).")
@click.option(
    "--github-stack",
    is_flag=True,
    help="Add a Tech Stack section read from the GitHub profile README (needs --github).",
)
@click.option(
    "--github-projects",
    is_flag=True,
    help="Add the projects listed in the GitHub profile README's tables (needs --github).",
)
@click.option(
    "--linkedin", help="LinkedIn URL or username shown in contacts (defaults to the profile URL)."
)
@click.option(
    "--link",
    multiple=True,
    metavar="LABEL=URL",
    help="Extra contact link, e.g. 'Portfolio=https://…' (repeatable).",
)
# --- scraping & session
@click.option(
    "--headless/--no-headless", default=True, show_default=True, help="Run the browser headless."
)
@click.option(
    "--login", is_flag=True, help="Open a browser to log in to LinkedIn and save the session."
)
@click.option("--extract-html", is_flag=True, help="Save the HTML of every profile section.")
@click.option("--parse-html", metavar="USERNAME", help="Parse saved section HTML into JSON.")
@click.option(
    "--generate-pdf", metavar="USERNAME", help="Render the CV from a username's saved JSON."
)
@click.option("--generate-key", is_flag=True, help="Generate a session encryption key and exit.")
# --- batch
@click.option(
    "--batch-file",
    type=click.Path(exists=True, dir_okay=False),
    help="CSV of profiles (url,name) to process in batch.",
)
@click.option("--create-sample-csv", is_flag=True, help="Write a sample batch CSV and exit.")
@click.option(
    "--max-concurrent",
    type=click.IntRange(1, 10),
    default=3,
    show_default=True,
    help="Concurrent profiles in batch mode.",
)
# --- misc
@click.option("--debug", is_flag=True, help="Verbose logging and tracebacks.")
@click.option("--no-banner", is_flag=True, help="Do not print the banner.")
def main(**kwargs):
    """Generate polished PDF or HTML CVs from LinkedIn profiles.

    \b
    Examples:
      linkedin-cv username
      linkedin-cv username --theme midnight --palette ocean
      linkedin-cv --from-json profile.json --photo me.jpg --email me@example.com --format html
      linkedin-cv --list-themes
    """
    o = SimpleNamespace(**kwargs)
    configure_structured_logging(level="DEBUG" if o.debug else "WARNING", json_logs=False)
    if not o.debug:  # WeasyPrint warns about every browser-only CSS property it skips
        logging.getLogger("weasyprint").setLevel(logging.ERROR)
    with CorrelationContext():
        try:
            _run(o)
        except KeyboardInterrupt:
            console.print("\n[yellow]⚠️  Cancelled[/yellow]")
            sys.exit(130)
        except (LinkedInCVError, click.BadParameter, ValueError, FileNotFoundError) as e:
            console.print(f"[red]❌ {e}[/red]")
            if o.debug:
                console.print_exception()
            sys.exit(1)
        except Exception as e:
            console.print(f"[red]❌ Unexpected error: {e}[/red]")
            if o.debug:
                console.print_exception()
            sys.exit(1)


def _run(o: SimpleNamespace) -> None:
    validator = SecurityValidator()
    for path in (o.output_dir, o.template, o.html_file, o.batch_file, o.from_json):
        if path:
            validator.validate_path(path)
    if o.parse_html:
        o.parse_html = validator.validate_username(o.parse_html)
    if o.generate_pdf:
        o.generate_pdf = validator.validate_username(o.generate_pdf)
    if o.profile_url:
        o.profile_url = validator.validate_linkedin_url(normalize_profile_url(o.profile_url))
    options = build_options(o, validator)

    if o.list_themes:
        print_themes()
        return
    if o.generate_key:
        from linkedin_cv.utils.encryption import generate_encryption_key

        key = generate_encryption_key()
        console.print(f"\n[bold green]✅ Encryption key:[/bold green] [cyan]{key}[/cyan]")
        console.print(f"[dim]Add to .env: ENCRYPTION_KEY={key}[/dim] — keep it secret.\n")
        return
    if not o.no_banner:
        display_banner()

    if o.create_sample_csv:
        from linkedin_cv.batch.processor import BatchProcessor

        BatchProcessor.create_sample_csv("profiles.csv")
        return
    if o.batch_file:
        from linkedin_cv.batch.processor import BatchProcessor

        profiles = BatchProcessor.load_from_csv(o.batch_file)
        console.print(f"[cyan]📄 Loaded {len(profiles)} profiles from {o.batch_file}[/cyan]")
        # Identity/contact overrides describe one person, so batch only takes the look.
        batch_options = CVOptions(
            colors=options.colors,
            palette=options.palette,
            show_photo=options.show_photo,
            photo_shape=options.photo_shape,
            hide_sections=options.hide_sections,
            page_size=options.page_size,
        )
        processor = BatchProcessor(
            output_dir=o.output_dir,
            theme=o.theme,
            output_format=o.output_format,
            headless=o.headless,
            add_qr_code=o.add_qr_code,
            max_concurrent=o.max_concurrent,
            options=batch_options,
        )
        results = asyncio.run(processor.process_batch(profiles))
        sys.exit(0 if results["failed"] == 0 else 1)
    if o.login:
        ok = asyncio.run(LinkedInScraper(debug=o.debug).login_interactive())
        sys.exit(0 if ok else 1)
    if o.parse_html:
        asyncio.run(parse_html_to_json(o.parse_html, o.output_dir, o.debug))
        return
    if o.generate_pdf:
        asyncio.run(generate_pdf_from_json(o.generate_pdf, o, options))
        return
    if o.extract_html:
        if not o.profile_url:
            raise click.BadParameter("a profile URL is required with --extract-html")
        asyncio.run(extract_all_html(o.profile_url, o.output_dir, o.headless, o.debug))
        return

    if o.from_json:
        with open(o.from_json, encoding="utf-8") as f:
            profile_data = json.load(f)
        if not isinstance(profile_data, dict):
            raise ValueError(f"{o.from_json} must contain a JSON object")
        output_file = asyncio.run(
            build_cv(
                profile_data,
                Path(o.output_dir),
                theme=o.theme,
                output_format=o.output_format,
                options=options,
                template_path=o.template,
                profile_url=o.profile_url,
            )
        )
        _print_done(output_file, profile_data)
        return

    if not o.profile_url and not o.html_file:
        o.profile_url = _profile_url_from_env_or_prompt()
    asyncio.run(generate_cv(o, options))


def _profile_url_from_env_or_prompt() -> str:
    """PROFILE_URL / LINKEDIN_PROFILE_URL from the environment or ./.env, else ask."""
    env = {**dotenv_values(".env"), **os.environ}
    url = env.get("PROFILE_URL") or env.get("LINKEDIN_PROFILE_URL")
    if url:
        console.print("[dim]ℹ️  Using PROFILE_URL from the environment[/dim]")
    else:
        url = console.input("[cyan]LinkedIn profile URL or username: [/cyan]").strip()
        if not url:
            raise click.BadParameter("a profile URL or username is required")
    return SecurityValidator.validate_linkedin_url(normalize_profile_url(url))


def _has_meaningful_data(profile_data: Dict[str, Any]) -> bool:
    return bool(
        profile_data.get("experience")
        or profile_data.get("education")
        or profile_data.get("skills")
        or profile_data.get("about")
    )


def _print_done(output_file: Path, profile_data: Dict[str, Any]) -> None:
    if not _has_meaningful_data(profile_data):
        console.print(
            Panel(
                "[bold yellow]⚠️  Limited data extracted[/bold yellow]\n\n"
                "Only basic information was found (no experience, education or skills).\n"
                "This usually means the LinkedIn session is missing or expired:\n"
                "run [bold]linkedin-cv --login[/bold] and try again.\n\n"
                "[dim]See docs/AUTHENTICATION_GUIDE.md[/dim]",
                border_style="yellow",
                padding=(1, 2),
            )
        )
    console.print(
        Panel(
            f"[bold green]✅ Done![/bold green]\n\n"
            f"Saved: [cyan]{output_file}[/cyan]\n"
            f"Size: [dim]{output_file.stat().st_size:,} bytes[/dim]",
            border_style="green",
            padding=(1, 2),
        )
    )


async def generate_cv(o: SimpleNamespace, options: CVOptions) -> None:
    """Scrape (or load) a profile, then export JSON or render the CV."""
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as progress:
        if o.html_file:
            task = progress.add_task("📂 Loading HTML file...", total=None)
            html_sections = {"profile": Path(o.html_file).read_text(encoding="utf-8")}
        else:
            task = progress.add_task("🔍 Scraping LinkedIn profile (all sections)...", total=None)
            scraper = LinkedInScraper(headless=o.headless, debug=o.debug)
            html_sections = await scraper.scrape_all_sections(o.profile_url)
        progress.remove_task(task)

        task = progress.add_task("📋 Parsing profile...", total=None)
        profile_data = ProfileParser(debug=o.debug).parse_sections(html_sections)
        progress.remove_task(task)
        console.print(
            f"   [green]✓[/green] Parsed {len(profile_data.get('sections', []))} sections"
        )

        if o.export_json:
            json_path = _export_json(profile_data, Path(o.output_dir), o.profile_url, o.debug)
            console.print(f"\n[green]✅ Profile data exported to {json_path}[/green]")
            console.print(f"[dim]Render it with: linkedin-cv --from-json {json_path}[/dim]")
            if not _has_meaningful_data(profile_data):
                console.print("[yellow]⚠️  Little data was extracted — run --login first.[/yellow]")
            return

        task = progress.add_task(
            f"🎨 Rendering {o.output_format.upper()} ({o.theme})...", total=None
        )
        output_file = await build_cv(
            profile_data,
            Path(o.output_dir),
            theme=o.theme,
            output_format=o.output_format,
            options=options,
            template_path=o.template,
            profile_url=o.profile_url,
        )
        progress.remove_task(task)
    _print_done(output_file, profile_data)


def _load_saved_sections(html_dir: Path) -> Dict[str, str]:
    """``{section: html}`` from the files --extract-html saved (index.html is a preview)."""
    return {
        f.stem: f.read_text(encoding="utf-8") for f in html_dir.glob("*.html") if f.stem != "index"
    }


def _export_json(
    profile_data: Dict[str, Any], output_path: Path, profile_url: Optional[str], debug: bool
) -> Path:
    """Save parsed profile data to ``<output>/<username>/profile_data.json``."""
    profile_data["username"] = resolve_username(profile_data, profile_url)
    if profile_url:
        profile_data["linkedin_url"] = profile_url
    user_dir = output_path / profile_data["username"]
    profile_data["_metadata"] = {
        "extracted_at": datetime.now().isoformat(),
        "profile_url": profile_url,
        "sections_found": len(profile_data.get("sections", [])),
        "has_meaningful_data": _has_meaningful_data(profile_data),
    }
    user_dir.mkdir(parents=True, exist_ok=True)
    json_path = user_dir / "profile_data.json"
    json_path.write_text(json.dumps(profile_data, indent=2, ensure_ascii=False), encoding="utf-8")
    return json_path


def _create_index_html(html_sections: dict, username: str, css_count: int) -> str:
    """Create an index.html file that combines all sections with styling.

    Args:
        html_sections: Dictionary of section names to HTML content
        username: LinkedIn username
        css_count: Number of CSS files downloaded

    Returns:
        Complete HTML string for index.html
    """
    from bs4 import BeautifulSoup

    # Start with the profile page as base
    profile_html = html_sections.get("profile", "<html><head></head><body></body></html>")
    soup = BeautifulSoup(profile_html, "lxml")

    # Update title
    if soup.title:
        soup.title.string = f"{username} - LinkedIn Profile"

    # Remove cookie notices, popups, and scripts
    if soup.head:
        # Remove all scripts (including cookie consent)
        for script in soup.find_all("script"):
            script.decompose()

        # Clear old stylesheet links
        for link in soup.head.find_all("link", rel="stylesheet"):
            link.decompose()

        # Add local CSS files
        for i in range(css_count):
            link = soup.new_tag("link", rel="stylesheet", href=f"css/linkedin_{i}.css")
            soup.head.append(link)

        # Add custom styles for clean continuous view
        style = soup.new_tag("style")
        style.string = """
        body { margin: 0; padding: 0; background: #f3f2ef; }

        /* Hide header and navigation */
        header,
        nav,
        .global-nav,
        .nav-bar,
        [class*="global-nav"],
        [class*="navigation"] {
            display: none !important;
        }

        /* Hide right sidebar and language selector */
        aside,
        .right-rail,
        .sidebar,
        [class*="right-rail"],
        [class*="aside"],
        [class*="sidebar"],
        [class*="language-selector"] {
            display: none !important;
        }

        /* Hide cookie banners and popups */
        [role="dialog"],
        [aria-modal="true"],
        .artdeco-modal,
        .msg-overlay-list-bubble,
        .global-nav__me-content,
        .notification-settings,
        [data-test-modal],
        iframe[name*="cookie"],
        #artdeco-gen-modal,
        .artdeco-toast-item {
            display: none !important;
        }

        /* Main content full width */
        main {
            max-width: 100%;
            width: 100%;
            margin: 0 auto;
            padding: 20px;
        }

        .section-divider {
            height: 20px;
            background: transparent;
        }
        .section-content {
            background: white;
            padding: 0;
            margin: 10px 0;
            border-radius: 8px;
            box-shadow: 0 0 0 1px rgb(0 0 0 / 8%), 0 2px 4px rgb(0 0 0 / 16%);
        }
        """
        soup.head.append(style)

    # Remove all scripts from body
    for script in soup.find_all("script"):
        script.decompose()

    # Remove cookie notices and modals
    for elem in soup.find_all(["div", "section"], attrs={"role": "dialog"}):
        elem.decompose()
    for elem in soup.find_all(["div", "section"], attrs={"aria-modal": "true"}):
        elem.decompose()
    for elem in soup.find_all(
        class_=lambda c: c and ("modal" in str(c).lower() or "cookie" in str(c).lower())
    ):
        elem.decompose()

    # Remove LinkedIn header/navigation
    for header in soup.find_all("header"):
        header.decompose()
    for nav in soup.find_all("nav"):
        nav.decompose()
    # Remove top nav by class
    for elem in soup.find_all(
        class_=lambda c: c and ("global-nav" in str(c).lower() or "nav-bar" in str(c).lower())
    ):
        elem.decompose()

    # Remove right sidebar (language selector, profile settings, etc.)
    # Common LinkedIn sidebar patterns
    for aside in soup.find_all("aside"):
        aside.decompose()
    for elem in soup.find_all(
        class_=lambda c: (
            c
            and (
                "right-rail" in str(c).lower()
                or "aside" in str(c).lower()
                or "sidebar" in str(c).lower()
            )
        )
    ):
        elem.decompose()
    # Remove language selector specifically
    for elem in soup.find_all(class_=lambda c: c and "language-selector" in str(c).lower()):
        elem.decompose()

    # Find main container
    main = soup.find("main") or soup.find("body")
    if main:
        # Keep the profile content as-is at the top
        # Add other sections below in order

        sections_with_data = []
        for section_key in [
            "experience",
            "education",
            "skills",
            "certifications",
            "projects",
            "languages",
            "volunteer",
            "honors",
            "publications",
        ]:
            if section_key in html_sections and html_sections[section_key]:
                sections_with_data.append(section_key)

        # Add sections in order
        for section_key in sections_with_data:
            section_html = html_sections[section_key]
            section_soup = BeautifulSoup(section_html, "lxml")

            # Remove scripts from section
            for script in section_soup.find_all("script"):
                script.decompose()

            # Create section container
            section_div = soup.new_tag("div", **{"class": "section-content"})

            # Extract main content from section
            section_main = section_soup.find("main")
            if section_main:
                for child in section_main.children:
                    if hasattr(child, "name"):
                        section_div.append(child)

            # Add divider
            divider = soup.new_tag("div", **{"class": "section-divider"})
            main.append(divider)
            main.append(section_div)

    return str(soup)


async def extract_all_html(profile_url: str, output_dir: str, headless: bool, debug: bool):
    """Extract HTML from all LinkedIn profile sections."""
    import json
    import re

    profile_url = normalize_profile_url(profile_url)

    # Extract username from URL
    match = re.search(r"linkedin\.com/in/([^/]+)", profile_url)
    if not match:
        raise ValueError("Could not extract username from profile URL")
    username = match.group(1)

    # Create output directories
    output_path = Path(output_dir)
    user_output_dir = output_path / username / "html"
    user_output_dir.mkdir(parents=True, exist_ok=True)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("🌐 Extracting HTML from all sections...", total=None)

        scraper = LinkedInScraper(headless=headless, debug=debug)
        html_sections = await scraper.scrape_all_sections(profile_url)

        progress.update(task, completed=True)
        console.print("   [green]✓[/green] HTML extraction completed!")

    # Save each section's HTML
    console.print("\n[cyan]Saving HTML files...[/cyan]")
    for section_name, html_content in html_sections.items():
        if html_content:
            html_file = user_output_dir / f"{section_name}.html"
            with open(html_file, "w", encoding="utf-8") as f:
                f.write(html_content)
            console.print(f"  ✓ {section_name}.html ({len(html_content):,} bytes)")
        else:
            console.print(f"  [dim]⊘ {section_name}.html (no data)[/dim]")

    # Extract and save CSS
    console.print("\n[cyan]Extracting CSS stylesheets...[/cyan]")
    css_dir = user_output_dir / "css"
    css_dir.mkdir(exist_ok=True)

    # Extract CSS from the profile page (main styles)
    import requests
    from bs4 import BeautifulSoup

    css_urls = set()
    profile_html = html_sections.get("profile", "")
    if profile_html:
        soup = BeautifulSoup(profile_html, "lxml")
        # Find all link tags with stylesheet
        for link in soup.find_all("link", rel="stylesheet"):
            href = link.get("href")
            if href:
                # Make absolute URL
                if href.startswith("//"):
                    href = "https:" + href
                elif href.startswith("/"):
                    href = "https://www.linkedin.com" + href
                elif not href.startswith("http"):
                    continue
                css_urls.add(href)

    # Download CSS files
    css_count = 0
    for css_url in css_urls:
        try:
            response = requests.get(css_url, timeout=10)
            if response.status_code == 200:
                # Create a simple filename from URL
                css_filename = f"linkedin_{css_count}.css"
                css_file = css_dir / css_filename
                with open(css_file, "wb") as f:
                    f.write(response.content)
                css_count += 1
                if debug:
                    console.print(f"  [dim]✓ {css_filename}[/dim]")
        except Exception as e:
            if debug:
                console.print(f"  [dim]⊗ Failed to download CSS: {str(e)}[/dim]")

    console.print(f"  ✓ Downloaded {css_count} CSS files")

    # Create index.html that combines all sections
    console.print("\n[cyan]Creating index.html...[/cyan]")
    index_html = _create_index_html(html_sections, username, css_count)
    index_file = user_output_dir / "index.html"
    with open(index_file, "w", encoding="utf-8") as f:
        f.write(index_html)
    console.print(f"  ✓ index.html ({len(index_html):,} bytes)")

    # Save metadata
    metadata = {
        "profile_url": profile_url,
        "username": username,
        "extracted_at": datetime.now().isoformat(),
        "sections": list(html_sections.keys()),
        "css_files": css_count,
    }
    metadata_file = user_output_dir / "metadata.json"
    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    console.print("\n[green]✅ HTML extraction complete![/green]")
    console.print(f"[cyan]Files saved in: {user_output_dir}[/cyan]")
    console.print(f"\n[bold]🌍 Open in browser:[/bold] file://{index_file.absolute()}")
    console.print(
        "\n[dim]Next step: Use option 2 to extract JSON or option 1 to generate PDF[/dim]"
    )


async def parse_html_to_json(username: str, output_dir: str, debug: bool):
    """Parse saved HTML files to extract JSON data."""
    import json

    output_path = Path(output_dir)
    user_output_dir = output_path / username
    html_dir = user_output_dir / "html"

    # Check if HTML directory exists
    if not html_dir.exists():
        raise ValueError(
            f"HTML directory not found: {html_dir}\nPlease run option 1 (Extract HTML) first."
        )

    # Load metadata
    metadata_file = html_dir / "metadata.json"
    if not metadata_file.exists():
        raise ValueError(f"Metadata file not found: {metadata_file}")

    with open(metadata_file) as f:
        metadata = json.load(f)

    console.print(f"[cyan]Parsing HTML for: {username}[/cyan]")
    console.print(f"[dim]Profile URL: {metadata.get('profile_url')}[/dim]")
    console.print(f"[dim]Extracted: {metadata.get('extracted_at')}[/dim]\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("📊 Parsing HTML and extracting data...", total=None)

        profile_data = ProfileParser(debug=debug).parse_sections(_load_saved_sections(html_dir))

        progress.update(task, completed=True)
        console.print("   [green]✓[/green] HTML parsing completed!")

    # Add metadata
    profile_data["_metadata"] = {
        "extracted_at": metadata.get("extracted_at"),
        "parsed_at": datetime.now().isoformat(),
        "profile_url": metadata.get("profile_url"),
        "username": username,
    }
    # Same fields as a normal JSON export, so --from-json names files after the profile.
    profile_data["username"] = username
    if metadata.get("profile_url"):
        profile_data["linkedin_url"] = metadata["profile_url"]

    # Save JSON
    json_file = user_output_dir / "profile_data.json"
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(profile_data, f, indent=2, ensure_ascii=False)

    console.print("\n[green]✅ JSON data extracted![/green]")
    console.print(f"[cyan]File saved: {json_file}[/cyan]")
    console.print(f"[dim]File size: {json_file.stat().st_size:,} bytes[/dim]")

    # Display summary
    console.print("\n[bold]Data Summary:[/bold]")
    for key, value in profile_data.items():
        if key.startswith("_"):
            continue
        if isinstance(value, list):
            console.print(f"  • {key}: {len(value)} items")
        elif value:
            preview = str(value)[:50] + "..." if len(str(value)) > 50 else str(value)
            console.print(f"  • {key}: {preview}")

    # Clean up HTML files
    import shutil

    if html_dir.exists():
        console.print("\n[dim]🧹 Cleaning up HTML files...[/dim]")
        shutil.rmtree(html_dir)
        console.print("[dim]✓ HTML files removed[/dim]")

    console.print("\n[cyan]💾 JSON data ready for PDF generation (option 1)[/cyan]")


async def generate_pdf_from_json(username: str, o: SimpleNamespace, options: CVOptions) -> None:
    """Render the CV from ``<output_dir>/<username>/profile_data.json`` (see --parse-html)."""
    json_file = Path(o.output_dir) / username / "profile_data.json"
    if not json_file.exists():
        raise FileNotFoundError(f"{json_file} not found — run --parse-html {username} first")
    profile_data = json.loads(json_file.read_text(encoding="utf-8"))
    profile_data.setdefault("username", username)
    output_file = await build_cv(
        profile_data,
        Path(o.output_dir),
        theme=o.theme,
        output_format=o.output_format,
        options=options,
        template_path=o.template,
        profile_url=o.profile_url,
    )
    _print_done(output_file, profile_data)


if __name__ == "__main__":
    main()
