# Laszershow Web Application

A Django portfolio and QA blog application for **laszershow.com**, containerized with Docker Compose and deployed to AWS Lightsail with static assets served via AWS S3 + CloudFront.

## Architecture

Designed for **low-cost 24/7 uptime (~$7/month)** with a persistent database that survives every deploy:

- **Compute & Database (Single AWS Lightsail Linux Instance — 1 GB RAM / $7/mo):**
  - `web`: Django + Gunicorn container (rebuilt and replaced on every deploy)
  - `db`: PostgreSQL 16 container backed by a persistent Docker named volume (`postgres_data`), untouched across deploys
  - `caddy`: Reverse proxy with automatic free Let's Encrypt HTTPS for `laszershow.com` and `www.laszershow.com`
- **Static Assets (~$0/mo):** AWS S3 + CloudFront CDN (using CloudFront's Always Free tier; no AWS WAF required for read-only static assets)
- **Container Registry ($0/mo):** GitHub Container Registry (`ghcr.io/laszershow/laszershow.com`)
- **Secrets ($0/mo):** GitHub Actions Secrets (no AWS Secrets Manager)
- **CI/CD:** GitHub Actions runs tests on pull requests and automatically builds, syncs static files to S3, invalidates CloudFront, deploys via SSH, and runs Django migrations on push to `main`.

## Git Workflow (Keeping the Repo Tidy)

This repo uses **GitHub Flow + Semantic Version Tags**:

1. **`main` is always production** — never push untested changes straight to `main`.
2. **Branch off `main` for every task:**
   ```bash
   git checkout main && git pull --ff-only
   git checkout -b feat/my-feature   # or fix/..., chore/...
   ```
3. **Open a Pull Request → `main`:** The `Continuous Integration` workflow runs Django checks, migrations check, unit tests, and a Docker build check before you merge.
4. **Squash & Merge** (with GitHub's *Automatically delete head branches* enabled under **Settings → General → Pull Requests**). Merging triggers `Deploy laszershow.com` automatically.
5. **Tag releases on `main`** when shipping meaningful milestones:
   ```bash
   git checkout main && git pull --ff-only
   git tag -a v1.0.1 -m "Fix UI layout and navbar bugs"
   git push origin v1.0.1
   ```
   *(Tip: Enable a GitHub Branch Protection rule on `main` requiring the `Continuous Integration / test` check to pass — that gives you the same safeguard as `develop` without maintaining an extra branch.)*

## Local Development

### Quick Start (SQLite, no Docker required)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py test
python manage.py runserver
```

### Full Docker Stack Locally (Django + PostgreSQL + Caddy)

```bash
cp .env.example .env
# Edit .env and set DJANGO_SECRET_KEY and DB_PASSWORD (leave CDN_DOMAIN blank for local static)
docker compose -f docker-compose.yml -f docker-compose.local.yml up --build
```

The site will be available at `http://localhost:8080`.

### Invoke Task Shortcuts

```bash
inv local.run         # Run local dev server
inv local.test        # Run Django checks & test suite
inv local.migrations  # Make and apply migrations
inv local.init        # Copy .env.example -> .env
inv docker.build      # Build production Docker image locally
inv docker.up         # Run full Docker + Postgres + Caddy stack on :8080
inv docker.down       # Stop local Docker stack
inv cdn.sync          # Manually collectstatic, upload to S3, and invalidate CloudFront
inv cdn.verify        # Verify S3 bucket and CloudFront access
```

## Production Setup (One-Time on AWS Lightsail)

1. **Create a Lightsail Instance:**
   - Platform: **Linux/Unix**, Blueprint: **OS Only → Ubuntu 24.04 LTS** (or 22.04), Plan: **$7/mo (1 GB RAM, 2 vCPU, 40 GB SSD)**.
   - Attach a **Lightsail Static IP** (free while attached to a running instance).
   - Under the instance's **Networking** tab, allow TCP ports **22 (SSH)**, **80 (HTTP)**, and **443 (HTTPS)**.
   - Point your DNS `A` records for `laszershow.com` and `www.laszershow.com` to the Static IP.

2. **Bootstrap the Instance:**
   Copy and run [scripts/setup_lightsail.sh](scripts/setup_lightsail.sh) once on the instance:
   ```bash
   scp -i /path/to/lightsail.pem scripts/setup_lightsail.sh ubuntu@<STATIC_IP>:~
   ssh -i /path/to/lightsail.pem ubuntu@<STATIC_IP> "bash ~/setup_lightsail.sh"
   ```

3. **Configure GitHub Repository Secrets (`Settings → Secrets and variables → Actions`):**

   | Secret | Required | Description |
   |---|---|---|
   | `LIGHTSAIL_HOST` | Yes | Lightsail Static IP address |
   | `LIGHTSAIL_USER` | Optional | SSH username (defaults to `ubuntu`) |
   | `LIGHTSAIL_SSH_KEY` | Yes | Private SSH key (`.pem`) for the Lightsail instance |
   | `DJANGO_SECRET_KEY` | Yes | Long random production Django secret key |
   | `DB_PASSWORD` | Yes | Strong password for the PostgreSQL database |
   | `DB_NAME` | Optional | Database name (defaults to `laszershow`) |
   | `DB_USER` | Optional | Database user (defaults to `laszershow`) |
   | `ALLOWED_HOSTS` | Optional | Extra comma-separated hosts (e.g., Static IP) |
   | `CDN_DOMAIN` | For CDN | CloudFront domain (e.g., `dc1wty5ummk5g.cloudfront.net`) |
   | `CDN_DISTRIBUTION_ID` | For CDN | CloudFront distribution ID for cache invalidation |
   | `S3_STORAGE_BUCKET` | For CDN | S3 bucket name for static files |
   | `S3_REGION` | Optional | AWS region (defaults to `us-west-2`) |
   | `S3_USER_ACCESS_KEY` | For CDN | IAM access key with S3 sync + CloudFront invalidation permissions |
   | `S3_USER_SECRET` | For CDN | IAM secret key for the CDN user |

4. **Deploy:** Merge to `main` (or manually trigger the **Deploy laszershow.com** workflow in GitHub Actions).
