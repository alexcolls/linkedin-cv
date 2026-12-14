# linkedin-cv: themeable PDF/HTML CVs from LinkedIn profiles
#
#   docker build -t linkedin-cv .
#   docker run --rm -v "$PWD/output:/data/output" linkedin-cv \
#       --from-json examples/sample_profile.json --theme midnight -o /data/output
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1 \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright

WORKDIR /app

# WeasyPrint renders through Pango/HarfBuzz; fonts give sane offline fallbacks.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 \
        fonts-dejavu-core fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml poetry.lock README.md ./
COPY src ./src
COPY examples ./examples

# Chromium (+ its system libraries) is only needed for scraping, but keeps the image self-contained.
RUN pip install "poetry>=2.0" \
    && poetry install --only main \
    && playwright install --with-deps chromium \
    && pip uninstall -y poetry \
    && rm -rf /var/lib/apt/lists/* /root/.cache

RUN useradd --create-home --uid 1000 cv \
    && mkdir -p /data/output /app/.session \
    && chown -R cv /data /app/.session
USER cv

HEALTHCHECK CMD linkedin-cv --list-themes > /dev/null || exit 1
ENTRYPOINT ["linkedin-cv", "--no-banner"]
CMD ["--help"]
