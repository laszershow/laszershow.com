"""Invoke tasks for local development, Docker Compose testing, and CDN management."""
import mimetypes
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Optional

import boto3
from botocore.exceptions import ClientError
from invoke import Collection, task

PROJECT_ROOT = Path(__file__).parent
IMAGE_TAGS = {"dev": "laszershow:dev", "prod": "laszershow:prod"}


# =============================================================================
# INTERNAL HELPERS
# =============================================================================

def _get_boto3_client(service_name: str) -> Optional[Any]:
    """Create a boto3 client from env vars or default AWS CLI credentials."""
    access_key = os.environ.get("AWS_ACCESS_KEY_ID") or os.environ.get("S3_USER_ACCESS_KEY")
    secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY") or os.environ.get("S3_USER_SECRET")
    region = os.environ.get("AWS_REGION") or os.environ.get("S3_REGION", "us-west-2")

    try:
        if access_key and secret_key:
            session = boto3.session.Session(
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                region_name=region,
            )
        else:
            session = boto3.session.Session(region_name=region)
        return session.client(service_name)
    except Exception as exc:
        print(f"Error creating {service_name} client: {exc}")
        return None


def _guess_content_type(file_path: str) -> str:
    """Guess a file's MIME type for S3 uploads."""
    content_type, _ = mimetypes.guess_type(file_path)
    return content_type or "application/octet-stream"


# =============================================================================
# GENERAL TASKS
# =============================================================================

@task
def get_commit_notes(c, staged_only=True):
    """Copy the current git diff to the clipboard for commit notes."""
    diff_cmd = ["git", "diff", "--staged"] if staged_only else ["git", "diff"]
    diff_output = subprocess.check_output(diff_cmd).decode("utf-8")

    if not diff_output:
        print("No changes detected in the diff.")
        return

    os_name = platform.system()
    if os_name == "Darwin":
        proc = subprocess.Popen(["pbcopy"], stdin=subprocess.PIPE)
        proc.communicate(diff_output.encode("utf-8"))
        print("Diff copied to clipboard (macOS).")
    elif os_name == "Windows":
        subprocess.run(["clip"], input=diff_output.encode("utf-8"), check=True)
        print("Diff copied to clipboard (Windows).")
    else:
        print(diff_output)


@task
def list_tasks(c):
    """List all available Invoke tasks."""
    c.run("invoke --list")


# =============================================================================
# LOCAL DEVELOPMENT TASKS
# =============================================================================

@task
def run_local(c, port=8000):
    """Run the Django development server locally."""
    c.run(f"python manage.py runserver 0.0.0.0:{port}", pty=True)


@task
def migrations(c):
    """Create and apply Django database migrations."""
    c.run("python manage.py makemigrations")
    c.run("python manage.py migrate")


@task
def test(c):
    """Run Django checks and the test suite with coverage."""
    c.run("python manage.py check")
    c.run("coverage run manage.py test", pty=True)
    c.run("coverage report --fail-under=80", pty=True)


@task
def lint(c):
    """Run ruff static analysis across the repository."""
    c.run("ruff check .", pty=True)


@task
def e2e(c, base_url=""):
    """Run Playwright browser E2E smoke tests (optionally against E2E_BASE_URL)."""
    env = {"E2E_BASE_URL": base_url} if base_url else None
    c.run("pytest tests/e2e/", env=env, pty=True)


@task
def smoke_dry_run(c, base_url="", headed=False):
    """Run Playwright smoke tests locally and print the telemetry JSON payload without uploading."""
    junit_path = PROJECT_ROOT / ".tmp-smoke-junit.xml"
    env = {"E2E_BASE_URL": base_url} if base_url else None
    headed_flag = "--headed" if headed else ""
    suite = "prod-smoke" if base_url else "playwright-e2e"

    try:
        result = c.run(
            f"pytest tests/e2e/ -v {headed_flag} --junitxml={junit_path}",
            env=env,
            pty=True,
            warn=True,
        )
        if junit_path.exists():
            c.run(
                f"python scripts/report_test_run.py --suite {suite} --junitxml {junit_path} --dry-run",
                pty=True,
            )
        if result.exited != 0:
            raise SystemExit(result.exited)
    finally:
        if junit_path.exists():
            junit_path.unlink()


@task
def ci_dry_run(c, skip_e2e=False):
    """Run the full CI check suite locally (ruff, tasks, Django checks, pytest + coverage, Playwright E2E)."""
    total_steps = 5 if skip_e2e else 6

    print(f"\n[1/{total_steps}] Lint Python with ruff...")
    c.run("ruff check .", pty=True)

    print(f"\n[2/{total_steps}] Verify Invoke tasks registration...")
    c.run("python scripts/check_tasks.py tasks.py", pty=True)

    print(f"\n[3/{total_steps}] Django system check...")
    c.run("python manage.py check", pty=True)

    print(f"\n[4/{total_steps}] Django migration consistency check...")
    c.run("python manage.py makemigrations --check --dry-run", pty=True)

    print(f"\n[5/{total_steps}] Unit tests with >=80% coverage floor...")
    c.run("pytest --cov=. --cov-report=term --cov-fail-under=80", pty=True)

    if not skip_e2e:
        print(f"\n[6/{total_steps}] Collect static files & run Playwright E2E smoke tests...")
        c.run("python manage.py collectstatic --noinput", pty=True)
        c.run("pytest tests/e2e/ -v", pty=True)

    print("\nCI dry-run passed.")


@task
def refresh_puzzles(c, slug="cipher-shift"):
    """Manually bump daily puzzle letter values for a daily game (default: cipher-shift)."""
    slug_arg = slug.strip() if slug else ""
    c.run(f"python manage.py refresh_daily_puzzles {slug_arg}".strip(), pty=True)


@task
def init_local_env(c):
    """Create a local .env file from .env.example if one does not exist."""
    env_file = PROJECT_ROOT / ".env"
    example_file = PROJECT_ROOT / ".env.example"

    if env_file.exists():
        print(".env already exists; skipping.")
        return
    if not example_file.exists():
        print(".env.example not found.")
        return

    shutil.copy(example_file, env_file)
    print("Created .env from .env.example. Fill in secrets as needed.")


@task
def superuser(c):
    """Create a local Django Admin superuser interactively."""
    c.run("python manage.py createsuperuser", pty=True)


@task
def load_test(c, base_url="http://127.0.0.1:8000", requests=60, concurrency=8):
    """Run the lightweight HTTP load-test baseline against a local or staging server."""
    c.run(
        f"python scripts/load_test.py --base-url {base_url} "
        f"--requests {requests} --concurrency {concurrency}",
        pty=True,
    )


def _git_lines(args: list[str]) -> list[str]:
    """Run a git command and return stripped non-empty output lines."""
    output = subprocess.check_output(["git", *args], text=True)
    return [line.strip() for line in output.splitlines() if line.strip()]


def _ref_exists(ref: str) -> bool:
    """Return True if a git ref exists locally."""
    return (
        subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", ref],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode
        == 0
    )


@task
def cleanup_branches(c, dry_run=False, remote=True):
    """Sync main/develop and prune merged/gone local and remote branches (safe for Squash & Merge)."""
    protected = {"main", "master", "develop"}

    dirty = _git_lines(["status", "--porcelain"])
    if dirty and not dry_run:
        print("Working tree has uncommitted changes. Commit or stash them before cleaning up branches.")
        raise SystemExit(1)

    print("Fetching and pruning stale remote references...")
    c.run("git fetch --prune origin")

    has_origin_develop = _ref_exists("origin/develop")

    current_branch = _git_lines(["branch", "--show-current"])
    if not dry_run:
        if not current_branch or current_branch[0] != "main":
            c.run("git checkout main")
        c.run("git pull --ff-only origin main")

        if has_origin_develop and _ref_exists("refs/heads/develop"):
            c.run("git checkout develop")
            c.run("git pull --ff-only origin develop")
            c.run("git checkout main")

    base_refs = ["origin/main"]
    if has_origin_develop:
        base_refs.append("origin/develop")

    # Local branches merged into main/develop OR whose remote tracking branch is [gone] (Squash & Merge)
    merged_local: set[str] = set()
    for base_ref in base_refs:
        merged_local.update(
            line.lstrip("* ").strip()
            for line in _git_lines(["branch", "--merged", base_ref])
        )

    gone_local: set[str] = set()
    for line in _git_lines(
        ["for-each-ref", "--format=%(refname:short)|%(upstream:track)", "refs/heads"]
    ):
        branch_name, _, track = line.partition("|")
        if "[gone]" in track:
            gone_local.add(branch_name.strip())

    local_targets = sorted((merged_local | gone_local) - protected)
    if local_targets:
        for branch in local_targets:
            if dry_run:
                print(f"[dry-run] Would delete local branch: {branch}")
            else:
                c.run(f"git branch -D {branch}")
    else:
        print("No merged or gone local branches to delete.")

    # Stale remote branches already merged into origin/main or origin/develop
    if remote:
        remote_targets: set[str] = set()
        for base_ref in base_refs:
            for ref in _git_lines(["branch", "-r", "--merged", base_ref]):
                if "->" in ref or not ref.startswith("origin/"):
                    continue
                branch_name = ref.removeprefix("origin/")
                if branch_name not in protected:
                    remote_targets.add(branch_name)

        if remote_targets:
            for branch in sorted(remote_targets):
                if dry_run:
                    print(f"[dry-run] Would delete remote branch: origin/{branch}")
                else:
                    c.run(f"git push origin --delete {branch}")
        else:
            print("No merged remote branches to delete.")

    remaining = [
        b.lstrip("* ").strip()
        for b in _git_lines(["branch"])
        if b.lstrip("* ").strip() not in protected and b.lstrip("* ").strip() not in set(local_targets)
    ]
    if remaining:
        print(f"Kept active/unmerged local branch(es): {', '.join(remaining)}")
    else:
        print("All tidy — only protected branch(es) remain locally.")


# =============================================================================
# DOCKER TASKS
# =============================================================================

@task
def build_image(c, env="prod", docker_flags=""):
    """Build the Docker image locally."""
    if env not in IMAGE_TAGS:
        raise ValueError(f"Unknown env '{env}'. Choose from: {', '.join(IMAGE_TAGS)}")
    c.run(f"docker build {docker_flags} -t {IMAGE_TAGS[env]} .")


@task
def docker_up(c, build=True):
    """Start the local Docker Compose stack (Django + Postgres + Caddy on :8080)."""
    flag = "--build" if build else ""
    c.run(
        f"docker compose -f docker-compose.yml -f docker-compose.local.yml up {flag}",
        pty=True,
    )


@task
def docker_down(c, volumes=False):
    """Stop the local Docker Compose stack (pass --volumes to wipe the local DB)."""
    flag = "-v" if volumes else ""
    c.run(f"docker compose -f docker-compose.yml -f docker-compose.local.yml down {flag}")


# =============================================================================
# CDN TASKS (S3 + CloudFront)
# =============================================================================

@task
def sync_cdn(c):
    """Collect static files locally, upload to S3, and invalidate CloudFront."""
    bucket_name = os.environ.get("S3_STORAGE_BUCKET")
    if not bucket_name:
        print("Error: S3_STORAGE_BUCKET environment variable is not set.")
        return

    c.run(
        "IS_DOCKER_BUILD=true DJANGO_SETTINGS_MODULE=laszershow.settings.prod "
        "python manage.py collectstatic --noinput"
    )

    static_dir = PROJECT_ROOT / "staticfiles"
    s3 = _get_boto3_client("s3")
    if not s3:
        return

    for root, _, files in os.walk(static_dir):
        for filename in files:
            local_path = os.path.join(root, filename)
            rel_path = os.path.relpath(local_path, static_dir).replace("\\", "/")
            s3_key = f"static/{rel_path}"
            s3.upload_file(
                local_path,
                bucket_name,
                s3_key,
                ExtraArgs={
                    "ContentType": _guess_content_type(local_path),
                    "CacheControl": "public, max-age=0, s-maxage=86400, must-revalidate",
                },
            )
            print(f"Uploaded: {s3_key}")

    distribution_id = os.environ.get("CDN_DISTRIBUTION_ID")
    if distribution_id:
        cloudfront = _get_boto3_client("cloudfront")
        if cloudfront:
            response = cloudfront.create_invalidation(
                DistributionId=distribution_id,
                InvalidationBatch={
                    "Paths": {"Quantity": 1, "Items": ["/static/*"]},
                    "CallerReference": str(int(time.time())),
                },
            )
            print(f"CloudFront invalidation created: {response['Invalidation']['Id']}")
    else:
        print("CDN_DISTRIBUTION_ID not set; skipping cache invalidation.")


@task
def verify_cdn(c):
    """Verify S3 bucket and CloudFront distribution connectivity."""
    bucket = os.environ.get("S3_STORAGE_BUCKET", "")
    distribution_id = os.environ.get("CDN_DISTRIBUTION_ID", "")

    if bucket:
        s3 = _get_boto3_client("s3")
        if s3:
            try:
                s3.head_bucket(Bucket=bucket)
                print(f"Connected to S3 bucket: {bucket}")
            except ClientError as exc:
                print(f"S3 error: {exc}")
    else:
        print("S3_STORAGE_BUCKET not set.")

    if distribution_id:
        cloudfront = _get_boto3_client("cloudfront")
        if cloudfront:
            try:
                cloudfront.get_distribution(Id=distribution_id)
                print(f"Connected to CloudFront distribution: {distribution_id}")
            except ClientError as exc:
                print(f"CloudFront error: {exc}")
    else:
        print("CDN_DISTRIBUTION_ID not set.")


# =============================================================================
# COLLECTION REGISTRATION
# =============================================================================

ns = Collection()
ns.add_task(list_tasks, "list")
ns.add_task(get_commit_notes, "commit-notes")

local_ns = Collection("local")
local_ns.add_task(run_local, "run")
local_ns.add_task(migrations, "migrations")
local_ns.add_task(test, "test")
local_ns.add_task(lint, "lint")
local_ns.add_task(e2e, "e2e")
local_ns.add_task(smoke_dry_run, "smoke-dry-run")
local_ns.add_task(ci_dry_run, "ci-dry-run")
local_ns.add_task(refresh_puzzles, "refresh-puzzles")
local_ns.add_task(init_local_env, "init")
local_ns.add_task(superuser, "superuser")
local_ns.add_task(load_test, "load-test")
local_ns.add_task(cleanup_branches, "cleanup-branches")

docker_ns = Collection("docker")
docker_ns.add_task(build_image, "build")
docker_ns.add_task(docker_up, "up")
docker_ns.add_task(docker_down, "down")

cdn_ns = Collection("cdn")
cdn_ns.add_task(sync_cdn, "sync")
cdn_ns.add_task(verify_cdn, "verify")

ns.add_collection(local_ns)
ns.add_collection(docker_ns)
ns.add_collection(cdn_ns)
