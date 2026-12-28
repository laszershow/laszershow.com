# Contributing to laszershow.com

Thanks for taking a look at **laszershow.com**! This guide covers local setup, branching, commit conventions, and how automated releases work.

---

## 1. Local Setup

### Quick Start (SQLite, no Docker needed)

```bash
git clone https://github.com/laszershow/laszershow.com.git
cd laszershow.com

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py test
python manage.py runserver
```

### Full Docker Stack (Django + PostgreSQL + Caddy)

```bash
cp .env.example .env
# Set DJANGO_SECRET_KEY and DB_PASSWORD in .env (leave CDN_DOMAIN blank locally)
docker compose -f docker-compose.yml -f docker-compose.local.yml up --build
```

The app runs at `http://localhost:8080`.

---

## 2. Branching & Pull Request Workflow

This repo uses a **`feature/* → develop → main`** daily promotion flow to keep the git graph detailed while cutting release tags only on `main`:

1. Sync `develop` and create a short-lived branch:
   ```bash
   git checkout develop && git pull --ff-only origin develop
   git checkout -b feat/short-description   # or fix/..., docs/..., chore/...
   ```
2. Make your changes and run the local CI dry-run (see Section 4).
3. Open a Pull Request targeting **`develop`** and merge via **Squash & Merge**:
   - Each feature PR is preserved as one clean commit on `develop` and its head branch is deleted automatically.
   - Feature PRs into `develop` skip heavy GitHub Actions runs and do **not** create release tags.
4. Once a day (or when ready to ship), open a promotion Pull Request from **`develop` → `main`** using a **Conventional Commit PR title** (see Section 3) and merge via **Create a merge commit** (not squash):
   - `Continuous Integration` (`pr-title`, `test`, and `playwright-e2e`) runs on this promotion PR.
   - Using a merge commit preserves every individual PR commit from `develop` in the git graph, keeps `develop` and `main` cleanly connected with zero divergence, and cuts **one** SemVer release tag on `main` for the entire batch.
5. Run `just clean-branches --apply` at the end of the day to sync `main`/`develop` and prune old merged branches (run `just clean-branches` first for a dry-run).

---

## 3. Conventional Commits & Automatic Releases

Every PR title is validated by CI against the [Conventional Commits](https://www.conventionalcommits.org/) format:

```text
<type>[optional scope][!]: <short description>
```

Because PRs are squash-merged into `main` using the PR title, **merging to `main` automatically deploys to AWS Lightsail and creates the next Semantic Version tag + GitHub Release**:

| PR Title Prefix | Example | Release Bump |
|---|---|---|
| `feat!:` / `fix!:` or `BREAKING CHANGE:` in body | `feat!: migrate blog API to v2` | **Major** (`v1.0.0` → `v2.0.0`) |
| `feat:` | `feat: add user registration` | **Minor** (`v1.0.0` → `v1.1.0`) |
| `fix:` / `perf:` / `refactor:` | `fix(navbar): align mobile toggle` | **Patch** (`v1.0.0` → `v1.0.1`) |
| `docs:` / `chore:` / `ci:` / `test:` / `style:` / `build:` | `docs: clarify local setup` | Deploys cleanly; **no new release tag** |

---

## 4. Checks to Run Before Opening a PR

Install [`just`](https://github.com/casey/just) (`brew install just` / `winget install Casey.Just`), then run the full local CI dry-run (lint, Django system/migration checks, pytest with >=80% coverage floor, and Playwright E2E):

```bash
just ci-dry-run

# Faster pass without Playwright E2E
just ci-dry-run --skip-e2e
```

Or run individual checks directly:

```bash
ruff check .
python manage.py check
python manage.py makemigrations --check --dry-run
pytest --cov=. --cov-fail-under=80
pytest tests/e2e/ -v
```

Optional: install the local pre-commit hook so `ruff` runs automatically on commit:

```bash
pre-commit install
```

---

## 5. Code & Security Guidelines

- Follow **PEP 8** with 4-space indentation.
- Keep `dev` working out of the box with **zero AWS credentials** required.
- **Never commit secrets, `.env` files, `.pem` keys, or local SQLite databases.** Use `.env.example` for placeholder variable names only.
- Add or update tests whenever you add routes, models, or scripts.
