# LinkedIn CV Generator

[![CI](https://github.com/alexcolls/linkedin-cv/actions/workflows/ci.yml/badge.svg)](https://github.com/alexcolls/linkedin-cv/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%E2%80%933.14-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Turn a LinkedIn profile into a polished, print-ready CV, as a PDF or a single
self-contained HTML file. Pick one of nine themes, recolour it, and add your
own photo and contact details. You can also skip scraping entirely and render
from a JSON file you control.

## Themes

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
  certifications, projects, volunteering, publications, honours and courses.
- **9 themes × 6 palettes**, custom primary/secondary/accent colours.
- **Your photo, your details**: replace or remove the profile picture (local
  file or URL, auto-rotated and square-cropped), choose its shape, and override
  name, headline, location, summary, email, phone, website, GitHub, LinkedIn,
  plus any number of extra links.
- **PDF or HTML** from the same renderer: one standalone file with inlined CSS
  and embedded images.
- **Hide sections**, choose **A4 / Letter / Legal**, QR code to your profile.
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
| | `--hide SECTION` | Repeatable: `about` `experience` `education` `skills` `languages` `certifications` `projects` `volunteer` `publications` `honors` `courses` |
| | `--no-qr-code` | Leave out the QR code |
| | `-t, --template FILE` | Your own Jinja2 template |
| Photo | `--photo PATH\|URL` | Replace the profile picture |
| | `--no-photo` | No picture |
| | `--photo-shape` | `circle`, `rounded` or `square` |
| Identity | `--name` `--headline` `--location` `--summary` | Override profile text |
| Contact | `--email` `--phone` `--website` `--github` `--linkedin` | Contact details (GitHub/LinkedIn accept a username or URL) |
| | `--link LABEL=URL` | Extra links, repeatable |
| Output | `-o, --output-dir` | Default `./output`; files go to `<dir>/<username>/` |
| | `--format` | `pdf` (default) or `html` |
| Scraping | `--login` | Interactive login, saves the session |
| | `--headless/--no-headless` | Browser visibility |
| | `--extract-html` / `--parse-html USER` / `--generate-pdf USER` | Step-by-step workflow (see [docs/WORKFLOW.md](docs/WORKFLOW.md)) |
| Batch | `--batch-file CSV` / `--create-sample-csv` / `--max-concurrent N` | Many profiles at once |
| Other | `--list-themes` / `--generate-key` / `--debug` / `--no-banner` | |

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
  "experience": [{ "title": "…", "company": "…", "duration": "…", "location": "…", "description": "…", "skills": ["Go"] }],
  "education": [{ "institution": "…", "degree": "…", "field": "…", "duration": "…" }],
  "skills": [{ "name": "Go", "endorsements": 12 }],
  "languages": [{ "name": "Spanish", "proficiency": "Native" }]
}
```

[examples/sample_profile.json](examples/sample_profile.json) shows every section.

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
| `src/linkedin_cv/pdf/builder.py` | The pipeline: photo, QR code, render, write |
| `src/linkedin_cv/pdf/generator.py` | HTML/PDF rendering (Jinja2 + WeasyPrint) |
| `src/linkedin_cv/pdf/templates/` | Themes and shared `_partials/` |
| `tests/{unit,integration,e2e}/` | The three test tiers |
| `scripts/render_previews.py` | Regenerates `docs/themes/*.png` |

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
