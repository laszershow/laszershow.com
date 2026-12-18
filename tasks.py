"""Invoke tasks for local development, Docker testing, and CDN management."""
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path
from invoke import Collection, task
from laszershow import utils

PROJECT_ROOT = Path(__file__).parent


# =============================================================================
# GENERAL TASKS
# =============================================================================

@task
def get_commit_notes(c, staged_only=True):
    """Copy the current git diff to the system clipboard for commit notes."""
    diff_command = ["git", "diff", "--staged"] if staged_only else ["git", "diff"]
    diff_output = subprocess.check_output(diff_command).decode("utf-8")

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
    """Run Django checks and the test suite."""
    c.run("python manage.py check")
    c.run("python manage.py test", pty=True)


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


# =============================================================================
# DOCKER TASKS
# =============================================================================

@task
def build_image(c, env="prod", docker_flags=""):
    """Build the Docker image locally."""
    env_config = utils.validate_env(env)
    image_name = utils.get_docker_image_name(env_config)
    c.run(f"docker build {docker_flags} -t {image_name} .")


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

    c.run("IS_DOCKER_BUILD=true DJANGO_SETTINGS_MODULE=laszershow.settings.prod python manage.py collectstatic --noinput")

    static_dir = PROJECT_ROOT / "staticfiles"
    s3 = utils.get_boto3_client("s3")
    if not s3:
        print("Error: Could not initialize S3 client.")
        return

    for root, _, files in os.walk(static_dir):
        for filename in files:
            local_path = os.path.join(root, filename)
            rel_path = os.path.relpath(local_path, static_dir).replace("\\", "/")
            s3_key = f"static/{rel_path}"
            content_type = utils.guess_content_type(local_path)
            s3.upload_file(
                local_path,
                bucket_name,
                s3_key,
                ExtraArgs={
                    "ContentType": content_type,
                    "CacheControl": "max-age=86400",
                },
            )
            print(f"Uploaded: {s3_key}")

    distribution_id = os.environ.get("CDN_DISTRIBUTION_ID")
    if distribution_id:
        cloudfront = utils.get_boto3_client("cloudfront")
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
    utils.verify_s3_bucket(bucket)
    utils.verify_cloudfront(distribution_id)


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
local_ns.add_task(init_local_env, "init")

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
