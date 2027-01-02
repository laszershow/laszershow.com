# laszershow.com — Task runner (`just --list`)

set shell := ["bash", "-euo", "pipefail", "-c"]

py := if path_exists(".venv/bin/python") == "true" { ".venv/bin/python" } else { "python3" }
pytest := if path_exists(".venv/bin/pytest") == "true" { ".venv/bin/pytest" } else { "pytest" }
ruff := if path_exists(".venv/bin/ruff") == "true" { ".venv/bin/ruff" } else { "ruff" }

# Show available tasks
default:
    @just --list

# Run the Django development server locally
run port="8000":
    {{py}} manage.py runserver 0.0.0.0:{{port}}

# Run Django checks and pytest with >=80% coverage floor
test:
    {{py}} manage.py check
    {{pytest}} --cov=. --cov-report=term --cov-fail-under=80

# Run ruff static analysis across the repository
lint:
    {{ruff}} check .

# Run Playwright browser E2E smoke tests (optionally against a base URL)
e2e base_url="":
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -n "{{base_url}}" ]; then
        E2E_BASE_URL="{{base_url}}" {{pytest}} tests/e2e/ -v
    else
        {{pytest}} tests/e2e/ -v
    fi

# Run automated WCAG 2.1 AA accessibility checks via axe-core in Playwright
a11y base_url="":
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -n "{{base_url}}" ]; then
        E2E_BASE_URL="{{base_url}}" {{pytest}} tests/e2e/test_a11y.py -v
    else
        {{pytest}} tests/e2e/test_a11y.py -v
    fi

# Full local CI dry-run (pass --skip-e2e to skip Playwright E2E)
ci-dry-run *flags:
    #!/usr/bin/env bash
    set -euo pipefail
    SKIP_E2E=false
    for arg in {{flags}}; do
        if [ "$arg" = "--skip-e2e" ]; then
            SKIP_E2E=true
        fi
    done

    TOTAL=5
    if [ "$SKIP_E2E" = "true" ]; then
        TOTAL=4
    fi

    echo ""
    echo "[1/${TOTAL}] Lint Python with ruff..."
    {{ruff}} check .

    echo ""
    echo "[2/${TOTAL}] Django system check..."
    {{py}} manage.py check

    echo ""
    echo "[3/${TOTAL}] Django migration consistency check..."
    {{py}} manage.py makemigrations --check --dry-run

    echo ""
    echo "[4/${TOTAL}] Unit tests with >=80% coverage floor..."
    {{pytest}} --cov=. --cov-report=term --cov-fail-under=80

    if [ "$SKIP_E2E" = "false" ]; then
        echo ""
        echo "[5/${TOTAL}] Collect static files & run Playwright E2E smoke tests..."
        {{py}} manage.py collectstatic --noinput
        {{pytest}} tests/e2e/ -v
    fi

    echo ""
    echo "CI dry-run passed."

# Run Playwright smoke tests and print telemetry JSON payload without uploading
smoke-dry-run base_url="" *flags:
    #!/usr/bin/env bash
    set -euo pipefail
    JUNIT=".tmp-smoke-junit.xml"
    trap 'rm -f "$JUNIT"' EXIT
    SUITE="playwright-e2e"
    STATUS=0
    if [ -n "{{base_url}}" ]; then
        SUITE="prod-smoke"
        E2E_BASE_URL="{{base_url}}" {{pytest}} tests/e2e/ -v {{flags}} --junitxml="$JUNIT" || STATUS=$?
    else
        {{pytest}} tests/e2e/ -v {{flags}} --junitxml="$JUNIT" || STATUS=$?
    fi
    if [ -f "$JUNIT" ]; then
        {{py}} scripts/report_test_run.py --suite "$SUITE" --junitxml "$JUNIT" --dry-run
    fi
    exit $STATUS

# Dry-run cleanup of merged/gone local & remote branches (pass --apply to delete)
clean-branches *args:
    {{py}} scripts/clean_branches.py {{args}}

# Create and apply Django database migrations
migrations:
    {{py}} manage.py makemigrations
    {{py}} manage.py migrate

# Create a local .env file from .env.example if missing
init:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f .env ]; then
        echo ".env already exists; skipping."
    elif [ ! -f .env.example ]; then
        echo ".env.example not found."
        exit 1
    else
        cp .env.example .env
        echo "Created .env from .env.example. Fill in secrets as needed."
    fi

# Create a local Django Admin superuser interactively
superuser:
    {{py}} manage.py createsuperuser

# Manually bump daily puzzle letter values for a daily game
refresh-puzzles slug="cipher-shift":
    {{py}} manage.py refresh_daily_puzzles {{slug}}

# Run lightweight HTTP load-test baseline against a local or staging server
load-test base_url="http://127.0.0.1:8000" requests="60" concurrency="8":
    {{py}} scripts/load_test.py --base-url "{{base_url}}" --requests "{{requests}}" --concurrency "{{concurrency}}"

# Sync recent prod QA test telemetry into local dev (pass --seed for offline sample data)
sync-qa-data *flags:
    {{py}} manage.py sync_qa_telemetry {{flags}}

# Copy staged git diff to clipboard for commit notes
commit-notes:
    #!/usr/bin/env bash
    set -euo pipefail
    DIFF="$(git diff --staged)"
    if [ -z "$DIFF" ]; then
        echo "No staged changes detected."
        exit 0
    fi
    if command -v pbcopy >/dev/null 2>&1; then
        printf '%s' "$DIFF" | pbcopy
        echo "Staged diff copied to clipboard (macOS)."
    elif command -v clip >/dev/null 2>&1; then
        printf '%s' "$DIFF" | clip
        echo "Staged diff copied to clipboard (Windows)."
    else
        printf '%s\n' "$DIFF"
    fi

# Build the Docker image locally (env: prod or dev)
docker-build env="prod" *flags:
    docker build {{flags}} -t "laszershow:{{env}}" .

# Start the local Docker Compose stack (Django + Postgres + Caddy on :8080)
docker-up *flags:
    docker compose -f docker-compose.yml -f docker-compose.local.yml up --build {{flags}}

# Stop the local Docker Compose stack (pass -v to wipe the local DB)
docker-down *flags:
    docker compose -f docker-compose.yml -f docker-compose.local.yml down {{flags}}

# Collect static files locally, upload to S3, and invalidate CloudFront
cdn-sync:
    {{py}} scripts/cdn.py sync

# Verify S3 bucket and CloudFront distribution connectivity
cdn-verify:
    {{py}} scripts/cdn.py verify
