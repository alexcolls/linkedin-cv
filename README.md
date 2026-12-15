# LinkedIn CV Generator

[![CI](https://github.com/alexcolls/linkedin-cv/actions/workflows/ci.yml/badge.svg)](https://github.com/alexcolls/linkedin-cv/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%E2%80%933.14-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Turn a LinkedIn profile into a polished, print-ready CV, as a PDF or a single
self-contained HTML file. Pick one of nine themes, recolour it, and add your
own photo and contact details. You can also skip scraping entirely and render
from a JSON file you control, or [call it from Python](#use-it-from-python).

## Themes

The gallery shows the author's own CV; open any theme as a PDF in [Examples](#examples).

| | | |
|:-:|:-:|:-:|
| <img src="docs/themes/modern.png" width="260"><br>`modern` | <img src="docs/themes/minimal.png" width="260"><br>`minimal` | <img src="docs/themes/midnight.png" width="260"><br>`midnight` |
| <img src="docs/themes/terminal.png" width="260"><br>`terminal` | <img src="docs/themes/elegant.png" width="260"><br>`elegant` | <img src="docs/themes/aurora.png" width="260"><br>`aurora` |
| <img src="docs/themes/creative.png" width="260"><br>`creative` | <img src="docs/themes/executive.png" width="260"><br>`executive` | <img src="docs/themes/classic.png" width="260"><br>`classic` |

Every theme works with six palettes (`ocean`, `forest`, `sunset`, `royal`,
`rose`, `graphite`) or your own colours. See [docs/TEMPLATES.md](docs/TEMPLATES.md)
to write a theme.

## Features

- **Complete extraction**: experience, education, skills, languages,
  certifications, projects, volunteering, publications, honours and courses,
  including every entry LinkedIn hides behind "Show more".
- **Company and school logos** next to each role and degree, downloaded once and
  embedded (initials when a company has no logo).
- **9 themes × 6 palettes**, custom primary/secondary/accent colours.
- **Your photo, your details**: replace or remove the profile picture (local
  file or URL, auto-rotated and square-cropped), choose its shape, and override
  name, headline, location, summary, email, phone, website, GitHub, LinkedIn,
  plus any number of extra links.
- **PDF or HTML** from the same renderer: one standalone file with inlined CSS
  and embedded images.
- **Hide sections**, choose **A4 / Letter / Legal**.
- **Any language**: `labels` in the profile JSON replace every word a theme
  prints (section titles, contact labels, the QR caption), and `lang` sets the
  page language. See [CV in another language](#cv-in-another-language).
- **QR codes** to your LinkedIn profile, plus your GitHub profile when you pass
  `--github` (so CVs outside tech keep a single code).
- **Tech stack from GitHub** for developer CVs: `--github-stack` reads the badges of
  the "Tech Stack" (or Skills/Tools) section of your GitHub profile README and adds
  one line per group: *Languages: Python · Go · Rust*. LinkedIn skills are often
  out of date; your README usually isn't.
- **Projects from GitHub**: `--github-projects` adds the projects listed in your
  README's tables (`| [name](url) | what it is |`), grouped by the heading above
  each table, one line per project.
- **Professional by default**: connection and endorsement counts, emoji and
  "Full-time" labels from LinkedIn are left out.
- **Scrape or not**: log in once and scrape, parse a saved LinkedIn page, or
  render straight from JSON.
- **Batch mode** for many profiles from a CSV.

## Quick start

```bash
git clone https://github.com/alexcolls/linkedin-cv.git
cd linkedin-cv
uv sync
uv run playwright install chromium   # only needed for scraping

# Try it without LinkedIn: the bundled sample profile
uv run linkedin-cv --from-json examples/sample_profile.json \
    --photo examples/avatar.jpg --theme midnight
# → output/avery-quinn/avery-quinn_midnight_<timestamp>.pdf
```

`./install.sh` installs a global `linkedin-cv` command instead, and `./run.sh`
opens an interactive menu.

WeasyPrint needs Pango on the system (`apt install libpango-1.0-0 libpangoft2-1.0-0`,
`brew install pango`). See the [WeasyPrint docs](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html).

### From your LinkedIn profile

```bash
linkedin-cv --login                      # once: log in in a real browser, session is saved
linkedin-cv your-username --theme aurora --palette ocean
```

Without a valid session LinkedIn only exposes name, headline and location. See
[docs/AUTHENTICATION_GUIDE.md](docs/AUTHENTICATION_GUIDE.md).

## Recipes

```bash
# Your own photo, rounded, and a contact line that isn't on LinkedIn
linkedin-cv you --photo ~/me.jpg --photo-shape rounded \
    --email you@example.com --phone '+34 600 000 000' --github you \
    --link 'Portfolio=https://you.dev' --link 'Talks=https://talks.you.dev'

# One-page-ish: drop the long tail, US Letter
linkedin-cv you --theme minimal --hide publications --hide courses --hide volunteer --page-size Letter

# A web page instead of a PDF
linkedin-cv you --theme terminal --format html

# Edit your data by hand, then render as often as you like
linkedin-cv you --json                    # → output/you/profile_data.json
$EDITOR output/you/profile_data.json
linkedin-cv --from-json output/you/profile_data.json --theme elegant

# Developer CV: GitHub QR code, plus the tech stack and projects from your GitHub profile README
linkedin-cv you --github you --github-stack --github-projects --theme terminal

# Brand colours
linkedin-cv you --color-primary '#0f766e' --color-accent '#f59e0b'
```

## Options

| Group | Option | Description |
| --- | --- | --- |
| Input | `PROFILE_URL` | LinkedIn URL or username (default: `PROFILE_URL` / `LINKEDIN_PROFILE_URL` from the environment or `.env`) |
| | `--from-json FILE` | Render from a profile JSON (no scraping) |
| | `--html-file FILE` | Parse a saved LinkedIn page |
| | `--json` | Export parsed data to JSON instead of rendering |
| Look | `--theme NAME` | One of the nine themes (default `modern`) |
| | `--palette NAME` | `ocean` `forest` `sunset` `royal` `rose` `graphite` |
| | `--color-primary/secondary/accent HEX` | Explicit colours (override the palette) |
| | `--page-size` | `A4` (default), `Letter`, `Legal` |
| | `--hide SECTION` | Repeatable: `about` `experience` `education` `skills` `tech_stack` `languages` `certifications` `projects` `volunteer` `publications` `honors` `courses` |
| | `--no-qr-code` | Leave out the QR codes (LinkedIn, and GitHub when given) |
| | `-t, --template FILE` | Your own Jinja2 template |
| Photo | `--photo PATH\|URL` | Replace the profile picture |
| | `--no-photo` | No picture |
| | `--photo-shape` | `circle`, `rounded` or `square` |
| Identity | `--name` `--headline` `--location` `--summary` | Override profile text |
| Contact | `--email` `--phone` `--website` `--github` `--linkedin` | Contact details (GitHub/LinkedIn accept a username or URL; `--github` also adds a GitHub QR code) |
| | `--github-stack` | Add a Tech Stack section from the GitHub profile README (needs `--github`) |
| | `--github-projects` | Add the projects listed in the GitHub profile README's tables (needs `--github`) |
| | `--link LABEL=URL` | Extra links, repeatable |
| Output | `-o, --output-dir` | Default `./output`; files go to `<dir>/<username>/` |
| | `--format` | `pdf` (default) or `html` |
| Scraping | `--login` | Interactive login, saves the session |
| | `--headless/--no-headless` | Browser visibility |
| | `--extract-html` / `--parse-html USER` / `--generate-pdf USER` | Step-by-step workflow (see [docs/WORKFLOW.md](docs/WORKFLOW.md)) |
| Batch | `--batch-file CSV` / `--create-sample-csv` / `--max-concurrent N` | Many profiles at once |
| Other | `--list-themes` / `--version` / `--generate-key` / `--debug` / `--no-banner` | |

`linkedin-cv --help` prints the same list.

## Profile JSON

`--from-json` accepts the format `--json` produces. Every field is optional:

```json
{
  "name": "Avery Quinn",
  "headline": "Staff Software Engineer",
  "location": "Barcelona, Spain",
  "about": "Multi-line\nsummary",
  "contact_info": { "email": "…", "phone": "…", "website": "…" },
  "experience": [{ "title": "…", "company": "…", "duration": "…", "location": "…", "description": "…", "skills": ["Go"], "logo_url": "https://…" }],
  "education": [{ "institution": "…", "degree": "…", "field": "…", "duration": "…", "logo_url": "https://…" }],
  "skills": [{ "name": "Go", "endorsements": 12 }],
  "tech_stack": [{ "category": "Languages", "skills": ["Go", "Rust"] }],
  "languages": [{ "name": "Spanish", "proficiency": "Native" }]
}
```

[examples/sample_profile.json](examples/sample_profile.json) shows every section.

### CV in another language

LinkedIn's text comes as you wrote it; the words the theme adds stay English
unless the profile JSON names them in `labels`. `lang` goes on `<html lang>`, so
screen readers and spell checkers of the HTML output know the language:

```json
{
  "lang": "es",
  "labels": {
    "about": "Sobre mí",
    "experience": "Experiencia",
    "education": "Formación",
    "skills": "Aptitudes",
    "languages": "Idiomas",
    "email": "Correo",
    "phone": "Teléfono",
    "qr": "Mi perfil de %s",
    "cv": "Currículum"
  }
}
```

Every key is optional; a theme keeps its own English wording, e.g.
"Professional Experience", for the ones left out. An unknown key is an error
that lists the valid ones:

| Keys | Replace |
| ---- | ------- |
| `about`, `experience`, `education`, `skills`, `tech_stack`, `languages`, `certifications`, `projects`, `volunteer`, `publications`, `honors`, `courses`, `github_projects`, `contact` | Section titles |
| `email`, `phone`, `website`, `linkedin`, `github` | Contact labels |
| `job_skills`, `grade`, `activities`, `credential_id`, `verification` | Words inside entries: before a role's skills, a degree's grade and activities, a certificate's ID and link |
| `qr` | QR code caption; `%s` becomes the site, e.g. "LinkedIn" |
| `cv` | The document title, after your name |

From Python, put the same keys in the profile dict.

## Use it from Python

Install a release into another project (Python 3.11.5+):

```bash
uv add "linkedin-cv @ https://github.com/alexcolls/linkedin-cv/releases/download/v1.2.0/linkedin_cv-1.2.0-py3-none-any.whl"
# or: pip install https://github.com/alexcolls/linkedin-cv/releases/download/v1.2.0/linkedin_cv-1.2.0-py3-none-any.whl
```

Then build CVs from any profile dict in the [Profile JSON](#profile-json) format:

```python
import asyncio
from linkedin_cv import CVOptions, build_cv, discover_themes

profile = {"name": "Avery Quinn", "headline": "Staff Engineer", "experience": [...]}

path = asyncio.run(
    build_cv(
        profile,
        theme="minimal",                    # any of sorted(discover_themes())
        output_file="cvs/acme-backend.pdf", # or output_dir=... for <dir>/<user>/<user>_<theme>_<time>.pdf
        options=CVOptions(
            contact={"email": "avery@example.com", "github": "averyq"},
            palette="ocean",
            hide_sections={"volunteer"},
            photo="me.jpg",                 # path or URL; show_photo=False for none
            github_stack=True,              # Tech Stack from the GitHub profile README
            github_projects=True,           # and the projects in its tables
        ),
    )
)
```

`build_cv` downloads the photo and logos, adds the QR codes and writes the PDF
(or HTML with `output_format="html"`). It is async; call it with `asyncio.run`
from synchronous code. `CVOptions` mirrors the [command-line options](#options).

## Examples

The author's CV, built from [profile_data.json](examples/alex-colls-outumuro/profile_data.json):

| Theme | With photo | Without photo |
| --- | --- | --- |
| `aurora` | [PDF](examples/alex-colls-outumuro/with-photo/cv_aurora.pdf) | [PDF](examples/alex-colls-outumuro/no-photo/cv_aurora_no-photo.pdf) |
| `classic` | [PDF](examples/alex-colls-outumuro/with-photo/cv_classic.pdf) | [PDF](examples/alex-colls-outumuro/no-photo/cv_classic_no-photo.pdf) |
| `creative` | [PDF](examples/alex-colls-outumuro/with-photo/cv_creative.pdf) | [PDF](examples/alex-colls-outumuro/no-photo/cv_creative_no-photo.pdf) |
| `elegant` | [PDF](examples/alex-colls-outumuro/with-photo/cv_elegant.pdf) | [PDF](examples/alex-colls-outumuro/no-photo/cv_elegant_no-photo.pdf) |
| `executive` | [PDF](examples/alex-colls-outumuro/with-photo/cv_executive.pdf) | [PDF](examples/alex-colls-outumuro/no-photo/cv_executive_no-photo.pdf) |
| `midnight` | [PDF](examples/alex-colls-outumuro/with-photo/cv_midnight.pdf) | [PDF](examples/alex-colls-outumuro/no-photo/cv_midnight_no-photo.pdf) |
| `minimal` | [PDF](examples/alex-colls-outumuro/with-photo/cv_minimal.pdf) | [PDF](examples/alex-colls-outumuro/no-photo/cv_minimal_no-photo.pdf) |
| `modern` | [PDF](examples/alex-colls-outumuro/with-photo/cv_modern.pdf) | [PDF](examples/alex-colls-outumuro/no-photo/cv_modern_no-photo.pdf) |
| `terminal` | [PDF](examples/alex-colls-outumuro/with-photo/cv_terminal.pdf) | [PDF](examples/alex-colls-outumuro/no-photo/cv_terminal_no-photo.pdf) |

Rebuild them after changing a theme, then refresh the README gallery:

```bash
uv run linkedin-cv --from-json examples/alex-colls-outumuro/profile_data.json \
    --theme minimal --name "Alex Colls" --github alexcolls --email alexcollsoutumuro@gmail.com
uv run python scripts/render_previews.py
```

[examples/sample_profile.json](examples/sample_profile.json) is a fictional profile
used by the tests.

## Docker

```bash
docker build -t linkedin-cv .
docker run --rm -v "$PWD/output:/data/output" linkedin-cv \
    --from-json examples/sample_profile.json --theme aurora -o /data/output
```

or `docker compose run --rm linkedin-cv …`. Details: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Development

```bash
uv sync
uv run playwright install chromium

uv run pytest                  # everything: unit → integration → e2e
uv run pytest -m unit          # fast, isolated (~10 s)
uv run pytest -m integration   # real Jinja + WeasyPrint rendering of every theme
uv run pytest -m e2e           # the CLI as a subprocess + headless Chromium

uv run ruff check . && uv run ruff format --check .
```

| Path | What |
| --- | --- |
| `src/linkedin_cv/cli.py` | Command-line interface |
| `src/linkedin_cv/scraper/` | Playwright scraper and HTML → data parser |
| `src/linkedin_cv/pdf/template_manager.py` | Theme discovery, options, template context |
| `src/linkedin_cv/__init__.py` | Public API: `build_cv`, `CVOptions`, `discover_themes` |
| `src/linkedin_cv/pdf/builder.py` | The pipeline: photo, logos, QR codes, render, write |
| `src/linkedin_cv/pdf/generator.py` | HTML/PDF rendering (Jinja2 + WeasyPrint) |
| `src/linkedin_cv/pdf/templates/` | Themes and shared `_partials/` |
| `tests/{unit,integration,e2e}/` | The three test tiers |
| `examples/alex-colls-outumuro/` | The author's CV in every theme |
| `scripts/render_previews.py` | Regenerates `docs/themes/*.png` from the example CVs |

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Responsible use

Scrape only profiles you own or have permission to use, and respect
LinkedIn's terms of service. Sessions are stored locally (optionally encrypted,
see `--generate-key`).

## 👤 Author

**Alex Colls Outumuro**

- 📧 Email: alexcollsoutumuro@gmail.com
- 💼 LinkedIn: [linkedin.com/in/alex-colls-outumuro](https://linkedin.com/in/alex-colls-outumuro)
- 🐙 GitHub: [@alexcolls](https://github.com/alexcolls)

## License

[MIT](LICENSE)
