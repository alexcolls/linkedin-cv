# linkedin-cv: themeable PDF/HTML CVs from LinkedIn profiles
#
#   docker build -t linkedin-cv .
#   docker run --rm -v "$PWD/output:/data/output" linkedin-cv \
#       --from-json examples/sample_profile.json --theme midnight -o /data/output
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_NO_CACHE=1 \
    PATH="/app/.venv/bin:$PATH" \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv

# WeasyPrint renders through Pango/HarfBuzz; fonts give sane offline fallbacks.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 \
        fonts-dejavu-core fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY examples ./examples

# Chromium (+ its system libraries) is only needed for scraping, but keeps the image self-contained.
RUN uv sync --locked --no-dev \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/* /root/.cache

RUN useradd --create-home --uid 1000 cv \
    && mkdir -p /data/output /app/.session \
    && chown -R cv /data /app/.session
USER cv

HEALTHCHECK CMD linkedin-cv --list-themes > /dev/null || exit 1
ENTRYPOINT ["linkedin-cv", "--no-banner"]
CMD ["--help"]
