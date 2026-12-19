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

This repo uses **GitHub Flow** with **Squash & Merge**:

1. Sync `main` and create a short-lived branch:
   ```bash
   git checkout main && git pull --ff-only
   git checkout -b feat/short-description   # or fix/..., docs/..., chore/...
   ```
2. Make your changes and run checks locally (see Section 4).
3. Open a Pull Request targeting `main` using a **Conventional Commit PR title** (see Section 3).
4. Once `Continuous Integration` (`pr-title` + `test`) passes, merge via **Squash & Merge** (using the PR title as the commit message). Merged branches are deleted automatically.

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

```bash
# Django system, migration, and unit tests
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test

# Or with pytest
pytest

# Verify Invoke tasks are registered (also runs via pre-commit)
python scripts/check_tasks.py tasks.py
```

Optional: install the local pre-commit hook so task registration is checked automatically on commit:

```bash
pre-commit install
```

---

## 5. Code & Security Guidelines

- Follow **PEP 8** with 4-space indentation.
- Keep `dev` working out of the box with **zero AWS credentials** required.
- **Never commit secrets, `.env` files, `.pem` keys, or local SQLite databases.** Use `.env.example` for placeholder variable names only.
- Add or update tests whenever you add routes, models, or scripts.
