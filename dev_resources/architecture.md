# Project Architecture

## Overview
This Django web application runs in Docker Compose on a single AWS Lightsail Linux instance ($7/mo, 1 GB RAM) with PostgreSQL on a persistent Docker volume, Caddy for automatic HTTPS, and static assets served via AWS S3 + CloudFront (without WAF).

## Components

### Web Application (`web`)
- Django 4.2 + Gunicorn running in a slim Python 3.11 Docker container
- Built and pushed to GitHub Container Registry (`ghcr.io`) by GitHub Actions

### Database (`db`)
- PostgreSQL 16 running in Docker Compose with a persistent named volume (`postgres_data`)
- Survives all application container rebuilds and deploys; schema updates are applied via `manage.py migrate`

### Reverse Proxy (`caddy`)
- Caddy 2 automatically provisions and renews Let's Encrypt TLS certificates for `laszershow.com` and `www.laszershow.com`
- Proxies HTTP/HTTPS requests to `web:8000` and serves `/media/` from `media_volume`

### Static Assets (CDN)
- AWS S3 bucket + CloudFront distribution (Always Free tier, AWS Shield Standard included, no WAF)
- Synced by GitHub Actions on push to `main` with automatic CloudFront cache invalidation

### Secret Management
- GitHub Actions Secrets injected securely into `/opt/laszershow/.env` during deployment (no AWS Secrets Manager)
