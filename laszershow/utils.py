"""Utility helpers for laszershow tasks and deployment scripts."""
import mimetypes
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import boto3
from botocore.exceptions import ClientError

# --- Constants ---

ENV_OPTIONS: Dict[str, Dict[str, str]] = {
    "dev": {
        "dockerfile": "Dockerfile",
        "tag": "laszershow:dev",
        "port_mapping": "8000:8000",
        "settings": "laszershow.settings.dev",
    },
    "prod": {
        "dockerfile": "Dockerfile",
        "tag": "laszershow:prod",
        "port_mapping": "8000:8000",
        "settings": "laszershow.settings.prod",
    },
}


# --- General Utilities ---

def path_str(*args: Union[str, Path]) -> str:
    """Return a system-agnostic path as a string."""
    return str(Path(*args))


def dotenv_abs_path() -> Path:
    """Return the absolute path to the local .env file."""
    return Path(".env").absolute()


def guess_content_type(file_path: str) -> str:
    """Guess the MIME content type of a file based on its extension."""
    content_type, _ = mimetypes.guess_type(file_path)
    return content_type or "application/octet-stream"


# --- Environment & Configuration Utilities ---

def validate_env(env: Union[str, Dict[str, str]]) -> Dict[str, str]:
    """Validate an environment name ('dev' or 'prod') and return its config."""
    if isinstance(env, dict):
        return env

    if env not in ENV_OPTIONS:
        valid_envs = ", ".join(ENV_OPTIONS.keys())
        raise ValueError(f"Environment '{env}' not recognized. Valid options are: {valid_envs}")
    return ENV_OPTIONS[env]


def verify_environment_variables(required_vars: List[str]) -> Dict[str, Any]:
    """Check whether all required environment variables are set."""
    result: Dict[str, Any] = {
        "keys_checked": [],
        "keys_set": [],
        "keys_unset": [],
        "total_set": 0,
        "total_unset": 0,
        "is_complete": True,
    }

    for var_name in required_vars:
        var_value = os.environ.get(var_name)
        var_info = {"name": var_name, "is_set": bool(var_value)}
        result["keys_checked"].append(var_info)

        if var_value:
            result["keys_set"].append(var_info)
            result["total_set"] += 1
        else:
            result["keys_unset"].append(var_info)
            result["total_unset"] += 1
            result["is_complete"] = False

    return result


# --- AWS Service Client Utilities (S3 / CloudFront CDN) ---

def get_aws_credentials() -> Dict[str, Optional[str]]:
    """Retrieve AWS credentials from standard or S3-specific environment variables."""
    return {
        "access_key": os.environ.get("AWS_ACCESS_KEY_ID") or os.environ.get("S3_USER_ACCESS_KEY"),
        "secret_key": os.environ.get("AWS_SECRET_ACCESS_KEY") or os.environ.get("S3_USER_SECRET"),
        "region": os.environ.get("AWS_REGION") or os.environ.get("S3_REGION", "us-west-2"),
    }


def get_boto3_client(service_name: str) -> Optional[Any]:
    """Create a boto3 client using environment credentials or default AWS CLI config."""
    try:
        creds = get_aws_credentials()
        if creds["access_key"] and creds["secret_key"]:
            session = boto3.session.Session(
                aws_access_key_id=creds["access_key"],
                aws_secret_access_key=creds["secret_key"],
                region_name=creds["region"],
            )
        else:
            session = boto3.session.Session(region_name=creds["region"])
        return session.client(service_name)
    except Exception as e:
        print(f"Error creating {service_name} client: {e}")
        return None


def verify_cloudfront(distribution_id: str) -> bool:
    """Verify that the configured CloudFront distribution is reachable."""
    if not distribution_id:
        print("CloudFront distribution ID not provided.")
        return False

    cloudfront = get_boto3_client("cloudfront")
    if not cloudfront:
        return False

    try:
        cloudfront.get_distribution(Id=distribution_id)
        print(f"Successfully connected to CloudFront distribution: {distribution_id}")
        return True
    except ClientError as e:
        error_code = e.response.get("Error", {}).get("Code", "Unknown")
        print(f"CloudFront Error ({error_code}): {e}")
        return False


def verify_s3_bucket(bucket_name: str) -> bool:
    """Verify that the configured S3 bucket exists and is accessible."""
    if not bucket_name:
        print("S3 bucket name not provided.")
        return False

    s3 = get_boto3_client("s3")
    if not s3:
        return False

    try:
        s3.head_bucket(Bucket=bucket_name)
        print(f"Successfully connected to S3 bucket: {bucket_name}")
        return True
    except ClientError as e:
        error_code = e.response.get("Error", {}).get("Code", "Unknown")
        print(f"S3 Error ({error_code}): {e}")
        return False


def get_docker_image_name(env_config: Dict[str, str]) -> str:
    """Return the local Docker image tag for the given environment config."""
    return env_config.get("tag", "laszershow:dev")
