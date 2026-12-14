# Deployment

`linkedin-cv` is a command-line tool: it runs, writes a file and exits. Deploying
it means making that command available somewhere: a container or a machine.

## Docker

The image bundles Python 3.12, WeasyPrint's system libraries, fonts and a
Playwright Chromium, and runs as an unprivileged user (`cv`, uid 1000).

```bash
docker build -t linkedin-cv .

# Render from JSON (no LinkedIn access needed)
docker run --rm -v "$PWD/output:/data/output" linkedin-cv \
    --from-json examples/sample_profile.json --theme midnight -o /data/output

# Your own data and photo
docker run --rm \
    -v "$PWD/me:/data/in:ro" -v "$PWD/output:/data/output" linkedin-cv \
    --from-json /data/in/profile.json --photo /data/in/me.jpg -o /data/output
```

### Scraping from a container

Logging in to LinkedIn needs a visible browser, so do it once on the host
(`linkedin-cv --login`). The session is written to `.session/` in the project.
Mount that folder into the container:

```bash
docker run --rm \
    -v "$PWD/.session:/app/.session" -v "$PWD/output:/data/output" \
    linkedin-cv your-username -o /data/output
```

### Compose

`docker-compose.yml` wires up the same volumes (`./output`, `./sessions`):

```bash
docker compose build
docker compose run --rm linkedin-cv --from-json examples/sample_profile.json -o /data/output
docker compose run --rm linkedin-cv your-username --theme aurora -o /data/output
```

## Bare metal

Requirements: Python 3.11.5+, [uv](https://docs.astral.sh/uv/), and Pango ≥ 1.44 for WeasyPrint.

```bash
# Debian / Ubuntu
sudo apt install libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0
# macOS
brew install pango

uv sync --no-dev
uv run playwright install --with-deps chromium   # scraping only
uv run linkedin-cv --help
```

`./install.sh` automates this and installs a global `linkedin-cv` wrapper.

## Configuration

Settings can come from the environment or a `.env` file (see `.env.sample`):

| Variable | Purpose |
| --- | --- |
| `PROFILE_URL` (or `LINKEDIN_PROFILE_URL`) | Default profile when none is passed on the command line |
| `ENCRYPTION_KEY` | Encrypts the saved session (`linkedin-cv --generate-key`) |

Logging is quiet by default; add `--debug` for verbose output.

Keep `.env` and `.session/` out of images and version control: both are
already in `.gitignore` and `.dockerignore`.
