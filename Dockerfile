# Use slim Python image for reduced size
FROM python:3.11-slim AS builder

# Set build arguments
ARG APP_HOME=/app
ARG ENV_TYPE=production
# Add this near the top of your Dockerfile
ARG DJANGO_SETTINGS_MODULE=laszershow.settings.production
ENV DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE}

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    DJANGO_SETTINGS_MODULE=laszershow.settings.${ENV_TYPE}

WORKDIR ${APP_HOME}

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Create a virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy project files
COPY . .

# Collect static files
RUN python manage.py collectstatic --noinput

# Final stage
FROM python:3.11-slim

ARG APP_HOME=/app
ARG ENV_TYPE=production

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=laszershow.settings.${ENV_TYPE} \
    PATH="/opt/venv/bin:$PATH"

WORKDIR ${APP_HOME}

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv

# Copy application code and static files
COPY --from=builder ${APP_HOME} ${APP_HOME}

# Expose the port the app runs on
EXPOSE 8000

# Run gunicorn
CMD ["gunicorn", "laszershow.wsgi:application", "--bind", "0.0.0.0:8000"]