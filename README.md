# laszershow.com

[![Continuous Integration](https://github.com/laszershow/laszershow.com/actions/workflows/ci.yaml/badge.svg)](https://github.com/laszershow/laszershow.com/actions/workflows/ci.yaml)
[![Deploy laszershow.com](https://github.com/laszershow/laszershow.com/actions/workflows/merge_into_main.yaml/badge.svg)](https://github.com/laszershow/laszershow.com/actions/workflows/merge_into_main.yaml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE.txt)

Source code and infrastructure for **[laszershow.com](https://laszershow.com)** — a personal portfolio, engineering sandbox, `laszer//cade` arcade, and `laszer//focus` blog built with **Django**, **Docker Compose**, **PostgreSQL**, **Caddy**, **AWS Lightsail**, **S3 + CloudFront**, and **GitHub Actions**.

Engineered to run **24/7 on AWS for ~$7/month** with automated HTTPS, CI/CD deployments, and a persistent PostgreSQL database that survives every container redeploy.

---

## Architecture

```mermaid
flowchart LR
    User(["Visitor Browser"])
    CF["AWS CloudFront + S3\n(Static Assets / Always Free)"]

    subgraph Lightsail["AWS Lightsail Instance ($7/mo · 1 GB RAM)"]
        Caddy["Caddy 2\n(Auto Let's Encrypt HTTPS)"]
        Web["Django + Gunicorn\n(Python 3.12 Slim)"]
        DB[("PostgreSQL 16\n(Persistent Volume)")]
    end

    subgraph GitHub["GitHub"]
        GHA["GitHub Actions\n(CI + Deploy)"]
        GHCR["GitHub Container Registry\n(ghcr.io · Free)"]
    end

    User -->|HTTPS| Caddy
    User -->|Static CSS/JS/SVG| CF
    Caddy --> Web
    Web --> DB

    GHA -->|Build & Push Image| GHCR
    GHA -->|aws s3 sync + Invalidate| CF
    GHA -->|SSH + docker compose up & migrate| Lightsail
    GHCR -->|Pull Image| Web
```

### Stack & Monthly Cost

| Layer | Technology | Approx. Cost |
|---|---|---:|
| **Compute & Reverse Proxy** | 1 × AWS Lightsail Linux Instance (Ubuntu, 1 GB RAM, 2 vCPU, 40 GB SSD) + Caddy 2 (auto Let's Encrypt TLS) | **$7.00/mo** |
| **Application** | Django + Gunicorn in a multi-stage `python:3.12-slim` Docker container (non-root) | $0.00/mo |
| **Database** | PostgreSQL 16 in Docker Compose backed by a persistent named volume (`postgres_data`) | $0.00/mo |
| **Static Assets & CDN** | AWS S3 + CloudFront (Always Free tier: 1 TB transfer / 10M requests; AWS Shield Standard included) | ~$0.00/mo |
| **DNS & Email** | Cloudflare DNS + Email Routing (`contact@laszershow.com`) + Resend SMTP free tier (3,000/mo) | $0.00/mo |
| **Container Registry & CI/CD** | GitHub Actions + GitHub Container Registry (`ghcr.io`) + GitHub Secrets | $0.00/mo |
| **Total** | | **~$7.00/mo** |

---

## Project Structure

```text
.
├── .github/
│   ├── ISSUE_TEMPLATE/          # Bug report & feature request templates
│   ├── PULL_REQUEST_TEMPLATE.md # PR summary & Conventional Commit checklist
│   └── workflows/
│       ├── ci.yaml              # PR checks: PR title, task check, Django checks, tests, Docker build
│       └── merge_into_main.yaml # Main deploy: test -> GHCR -> S3/CDN -> Lightsail SSH -> SemVer release
├── home/                        # Home page (with Bug Zapper canvas mini-game) & About page
├── projects/                    # Database-backed projects showcase (stack filter, screenshots, devlog)
├── focus/                       # laszer//focus blog (drafts, categories, tags, detail view)
├── laszershow/                  # Core Django project
│   ├── settings/
│   │   ├── base.py              # Shared Django settings & logging
│   │   ├── dev.py               # Local dev settings (SQLite fallback or local Postgres)
│   │   └── prod.py              # Production security, PostgreSQL, and S3/CloudFront CDN
│   ├── static/laszershow/       # CSS glass panes, Bug Zapper game JS, and banner/backdrop assets
│   ├── templates/laszershow/    # Base layout (banner, inline SVG menu, sticky navbar, footer)
│   ├── templatetags/navbar.py   # Navigation link template tag
│   └── views.py                 # Container /health/ endpoint
├── scripts/
│   ├── cdn.py                   # S3 + CloudFront static asset sync & verification CLI
│   ├── clean_branches.py        # Safe main/develop sync & merged/gone branch cleanup
│   ├── compute_next_version.py  # Conventional Commit validator & SemVer bump calculator
│   └── setup_lightsail.sh       # One-time Ubuntu bootstrap (Docker, 1 GB swap, UFW firewall)
├── CONTRIBUTING.md              # Contributor setup, PR conventions, and auto-release rules
├── SECURITY.md                  # Private vulnerability reporting policy
├── Caddyfile                    # Automatic HTTPS reverse proxy config
├── Dockerfile                   # Multi-stage Python 3.12 production image
├── docker-compose.yml           # Production stack (db, web, caddy + persistent volumes)
├── docker-compose.local.yml     # Local HTTP override for testing Docker Compose on :8080
├── justfile                     # `just` CLI shortcuts for dev, CI dry-run, Docker, and CDN tasks
└── requirements.txt             # Pinned Python dependencies
```

---

## Local Development

### Option 1: Quick Start (SQLite, no Docker needed)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py test
python manage.py runserver
```

### Option 2: Full Docker Stack Locally (Django + PostgreSQL + Caddy)

```bash
cp .env.example .env
# Edit .env: set DJANGO_SECRET_KEY and DB_PASSWORD (leave CDN_DOMAIN blank for local static files)
docker compose -f docker-compose.yml -f docker-compose.local.yml up --build
```

The site will be available at `http://localhost:8080`.

### `just` Task Shortcuts

Install `just` once (`brew install just` on macOS, `winget install Casey.Just` on Windows), then run `just` to list all tasks:

```bash
just run                    # Run local dev server
just test                   # Run Django checks, pytest, and coverage floor (>=80%)
just lint                   # Run ruff static analysis
just e2e                    # Run Playwright headless Chromium smoke tests
just ci-dry-run             # Full local CI dry-run: ruff, checks, pytest+cov, Playwright E2E (--skip-e2e optional)
just smoke-dry-run          # Run Playwright smoke tests & print telemetry JSON payload
just sync-qa-data           # Sync recent prod QA telemetry into local dev (pass --seed offline)
just clean-branches         # Dry-run sync/prune of merged/gone branches (pass --apply to delete)
just refresh-puzzles        # Manually rotate daily arcade puzzle letter values
just migrations             # Make and apply migrations
just init                   # Copy .env.example -> .env
just superuser              # Create a local Django Admin superuser
just load-test              # Run lightweight HTTP load-test baseline
just docker-build           # Build production Docker image locally
just docker-up              # Start local Docker + Postgres + Caddy stack on :8080
just docker-down            # Stop local Docker stack (pass -v to reset local DB)
just cdn-sync               # Manually collectstatic, upload to S3, and invalidate CloudFront
just cdn-verify             # Verify S3 bucket and CloudFront connectivity
```

---

## Git & Automatic Release Workflow

This repository uses **`feature/* → develop → main` daily promotions + Conventional Commits + Automatic SemVer Releases**:

1. **`main` always reflects production** (protected by CI checks). **`develop`** is the persistent integration branch.
2. Branch off `develop` for day-to-day changes (`feat/...`, `fix/...`, `docs/...`, `chore/...`), verify locally with `just ci-dry-run`, and **Squash & Merge** PRs into `develop` (each PR is preserved as one clean commit on `develop`, head branches are deleted automatically, and no heavy GitHub Actions runs or release tags fire).
3. For daily/batch releases, open a promotion PR from **`develop` → `main`** with a **Conventional Commit PR title** (`feat:`, `fix:`, `docs:`, `chore:`, etc.) and merge via **Create a merge commit** (not squash):
   - `ci.yaml` validates the PR title, runs `ruff`, Django checks/migrations, `pytest` with >=80% coverage, Docker image build, and Playwright E2E.
   - Using a merge commit preserves all individual PR commits from `develop` in the git graph, prevents `develop`/`main` divergence, and cuts **one** SemVer tag on `main` for the batch.
4. Merging `develop` into `main` runs `merge_into_main.yaml`:
   - Runs tests → builds & pushes image to `ghcr.io` → syncs static assets to S3 & invalidates CloudFront → deploys to AWS Lightsail & runs migrations.
   - After deploy succeeds, automatically bumps the SemVer tag (`feat:` → minor, `fix:`/`perf:`/`refactor:` → patch, `!` / `BREAKING CHANGE:` → major; `docs:`/`chore:`/`ci:` skip tagging) and publishes a **GitHub Release** with auto-generated release notes.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full contribution guide.

---

## Production Setup (One-Time on AWS Lightsail)

1. **Provision a Lightsail Instance:**
   - **OS Only → Ubuntu 24.04 LTS**, Plan: **$7/mo (1 GB RAM, 2 vCPU, 40 GB SSD)**.
   - Attach a **Lightsail Static IP** (free while attached) and open TCP ports **22**, **80**, and **443** under **Networking**.
   - Point `A` records for `laszershow.com` and `www.laszershow.com` to the Static IP in **Lightsail → Domains & DNS**.

2. **Bootstrap the Instance:**
   ```bash
   chmod 400 /path/to/lightsail.pem
   scp -i /path/to/lightsail.pem scripts/setup_lightsail.sh ubuntu@<STATIC_IP>:~
   ssh -i /path/to/lightsail.pem ubuntu@<STATIC_IP> "bash ~/setup_lightsail.sh"
   ```

3. **Configure GitHub Secrets (`Settings → Secrets and variables → Actions`):**

   | Secret | Required | Description |
   |---|---|---|
   | `LIGHTSAIL_HOST` | Yes | Lightsail Static IP address |
   | `LIGHTSAIL_USER` | Optional | SSH username (defaults to `ubuntu`) |
   | `LIGHTSAIL_SSH_KEY` | Yes | Private SSH key (`.pem`) for the Lightsail instance |
   | `DJANGO_SECRET_KEY` | Yes | Long random production Django secret key |
   | `DB_PASSWORD` | Yes | Strong alphanumeric password for PostgreSQL |
   | `DB_NAME` | Optional | Database name (defaults to `laszershow`) |
   | `DB_USER` | Optional | Database user (defaults to `laszershow`) |
   | `CDN_DOMAIN` | For CDN | CloudFront distribution domain |
   | `CDN_DISTRIBUTION_ID` | For CDN | CloudFront distribution ID for cache invalidation |
   | `S3_STORAGE_BUCKET` | For CDN | S3 bucket name for static files |
   | `S3_REGION` | Optional | AWS region (defaults to `us-west-2`) |
   | `S3_USER_ACCESS_KEY` | For CDN | IAM access key with S3 sync + CloudFront invalidation permissions |
   | `S3_USER_SECRET` | For CDN | IAM secret key for the CDN user |
   | `BACKUP_S3_BUCKET` | Optional | Private S3 bucket name for nightly DB & media backups |
   | `TEST_TELEMETRY_TOKEN` | Optional | Bearer token for CI / nightly QA telemetry (`POST /api/test-runs/`) |
   | `ADMIN_URL_PATH` | Optional | Custom Django Admin URL path (defaults to `admin/`) |
   | `EMAIL_HOST` | Optional | SMTP server (e.g. `smtp.resend.com`; blank = console fallback) |
   | `EMAIL_PORT` | Optional | SMTP port (defaults to `587`) |
   | `EMAIL_USE_TLS` | Optional | Enable STARTTLS (defaults to `true`) |
   | `EMAIL_HOST_USER` | Optional | SMTP username (e.g. `resend`) |
   | `EMAIL_HOST_PASSWORD` | Optional | SMTP password / API key |
   | `DEFAULT_FROM_EMAIL` | Optional | Sender header (defaults to `laszershow.com <noreply@laszershow.com>`) |

See [docs/email-and-dns.md](docs/email-and-dns.md) for the full Cloudflare DNS, Email Routing (`contact@laszershow.com`), and Resend SMTP runbook.

4. **Deploy:** Merge to `main` (or trigger **Actions → Deploy laszershow.com → Run workflow**).

---

## Django Admin Access & Superuser Runbook

- **Local dev:** Run `just superuser` (or `python manage.py createsuperuser`), then visit `http://localhost:8000/admin/`.
- **Production (AWS Lightsail):**
  ```bash
  ssh -i /path/to/lightsail.pem ubuntu@<STATIC_IP>
  cd /opt/laszershow

  # List existing superusers
  docker compose exec web python manage.py shell -c "from django.contrib.auth import get_user_model; print(list(get_user_model().objects.filter(is_superuser=True).values_list('username', flat=True)))"

  # Create a new superuser
  docker compose exec web python manage.py createsuperuser

  # Reset an existing password
  docker compose exec web python manage.py changepassword <username>
  ```

---

## Nightly Backups & Restore (AWS Lightsail → Private S3)

1. Create a **private** S3 bucket (separate from your public CloudFront static bucket) with a lifecycle rule expiring old archives (e.g., 14 daily / 4 weekly).
2. Add `BACKUP_S3_BUCKET=<your-private-bucket>` to `/opt/laszershow/.env` on Lightsail and ensure the host has IAM credentials (`aws configure`) scoped to that bucket.
3. Copy `scripts/backup_lightsail.sh` and `scripts/restore_backup.sh` to `/opt/laszershow/scripts/` and schedule nightly via `crontab -e`:
   ```cron
   0 3 * * * /opt/laszershow/scripts/backup_lightsail.sh >> /var/log/laszershow_backup.log 2>&1
   ```
4. **Restore drill:**
   ```bash
   bash scripts/restore_backup.sh /path/to/postgres_TIMESTAMP.sql.gz /path/to/media_TIMESTAMP.tar.gz
   ```

---

## License

MIT — see [LICENSE.txt](LICENSE.txt).
