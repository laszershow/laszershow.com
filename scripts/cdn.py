#!/usr/bin/env python3
"""S3 + CloudFront CDN sync and verification CLI for laszershow.com."""
import argparse
import mimetypes
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Optional

import boto3
from botocore.exceptions import ClientError

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _get_boto3_client(service_name: str) -> Optional[Any]:
    """Create a boto3 client using AWS_* or legacy S3_USER_* credentials."""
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
    """Return the guessed MIME type for a static file, defaulting to octet-stream."""
    content_type, _ = mimetypes.guess_type(file_path)
    return content_type or "application/octet-stream"


def sync_cdn() -> int:
    """Collect static assets, upload them to S3, and invalidate CloudFront `/static/*`."""
    bucket_name = os.environ.get("S3_STORAGE_BUCKET")
    if not bucket_name:
        print("Error: S3_STORAGE_BUCKET environment variable is not set.")
        return 1

    env = os.environ.copy()
    env["IS_DOCKER_BUILD"] = "true"
    env["DJANGO_SETTINGS_MODULE"] = "laszershow.settings.prod"
    subprocess.run(
        [sys.executable, "manage.py", "collectstatic", "--noinput"],
        cwd=PROJECT_ROOT,
        env=env,
        check=True,
    )

    static_dir = PROJECT_ROOT / "staticfiles"
    s3 = _get_boto3_client("s3")
    if not s3:
        return 1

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
    return 0


def verify_cdn() -> int:
    """Check connectivity to the configured S3 bucket and CloudFront distribution."""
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
                return 1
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
                return 1
    else:
        print("CDN_DISTRIBUTION_ID not set.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage laszershow.com S3/CloudFront CDN.")
    parser.add_argument("action", choices=["sync", "verify"])
    args = parser.parse_args()
    return sync_cdn() if args.action == "sync" else verify_cdn()


if __name__ == "__main__":
    sys.exit(main())
