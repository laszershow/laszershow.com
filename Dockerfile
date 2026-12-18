# Stage 1: Builder
FROM python:3.11-slim AS builder

ARG APP_HOME=/app
ARG DJANGO_SETTINGS_MODULE=laszershow.settings.prod

ENV DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE} \
    IS_DOCKER_BUILD="true" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR ${APP_HOME}

# System build dependencies for C extensions (e.g., argon2-cffi, bcrypt, psycopg2)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libffi-dev \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Isolate dependencies in a virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

COPY . .

# Collect static files locally into /app/staticfiles (no AWS calls during build)
RUN python manage.py collectstatic --noinput


# Stage 2: Production runtime
FROM python:3.11-slim

ARG APP_HOME=/app
ARG DJANGO_SETTINGS_MODULE=laszershow.settings.prod

ENV DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR ${APP_HOME}

# Runtime shared library for PostgreSQL client
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder --chown=appuser:appuser ${APP_HOME} ${APP_HOME}

RUN mkdir -p ${APP_HOME}/mediafiles && chown -R appuser:appuser ${APP_HOME}/mediafiles

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/', timeout=3)" || exit 1

CMD ["gunicorn", "laszershow.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "2", "--timeout", "60"]
