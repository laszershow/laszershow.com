# Use slim Python image for reduced size
FROM python:3.11-slim AS builder

# Set build arguments
ARG APP_HOME=/app
ARG ENV_TYPE=production
ARG DJANGO_SETTINGS_MODULE=laszershow.settings.production
ENV DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE}

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on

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
ARG DJANGO_SETTINGS_MODULE=laszershow.settings.production

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE} \
    PATH="/opt/venv/bin:$PATH"

WORKDIR ${APP_HOME}

# Install runtime dependencies including nginx
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    nginx \
    && rm -rf /var/lib/apt/lists/*

# Create log directory with appropriate permissions
RUN mkdir -p /var/log && \
    touch /var/log/django.log && \
    chmod 666 /var/log/django.log

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv

# Copy application code and static files
COPY --from=builder ${APP_HOME} ${APP_HOME}

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port 8000 only (Lightsail will handle the HTTP/HTTPS termination)
EXPOSE 8000

# Start Nginx and Gunicorn
CMD ["sh", "-c", "service nginx start && gunicorn laszershow.wsgi:application --bind 0.0.0.0:8000"]