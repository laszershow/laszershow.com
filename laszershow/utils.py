import os
import contextlib
import json
import time
from typing import Dict, List, Any, Generator, Optional, Union
import boto3
from botocore.exceptions import ClientError
from pathlib import Path
import mimetypes

# Core environment configuration
ENV_OPTIONS = {
    "dev": {
        "dockerfile": "Dockerfile",
        "tag": "laszershow:dev",
        "port_mapping": "8000:8000",
        "settings": "development"
    },
    "staging": {
        "dockerfile": "Dockerfile",
        "tag": "laszershow:staging",
        "port_mapping": "8088:8000",
        "settings": "staging"
    },
    "prod": {
        "dockerfile": "Dockerfile",
        "tag": "laszershow:prod",
        "port_mapping": "80:8000",
        "settings": "production"
    }
}

def validate_env(env: Union[str, Dict]) -> Dict[str, str]:
    """
    Validate environment name and return its configuration.
    
    Args:
        env: Environment name or environment config dictionary
        
    Returns:
        Dict containing environment-specific configuration
    """
    # If already a dictionary, assume it's already validated
    if isinstance(env, dict):
        return env
        
    # Otherwise, look up the environment configuration
    if env not in ENV_OPTIONS:
        valid_envs = ", ".join(ENV_OPTIONS.keys())
        raise ValueError(f"Environment '{env}' not recognized. Valid options are: {valid_envs}")
    return ENV_OPTIONS[env]

def verify_secrets() -> bool:
    """
    Verifies that all required secrets from AWS Secrets Manager are set as environment variables.
    
    Returns:
        True if all required secrets are present, False otherwise
    """
    # First, log information about the secret retrieval process
    print("🔍 Retrieving secrets from AWS Secrets Manager...")
    
    try:
        # Get the secret (assuming you have a function like this)
        secret_dict = get_aws_secrets("laszershow/combined")
        print(f"✅ Retrieved secret with {len(secret_dict)} key-value pairs")
        
        # Print keys (without values for security)
        print(f"🔑 Secret contains keys: {', '.join(secret_dict.keys())}")
    except Exception as e:
        print(f"❌ Error retrieving secret: {str(e)}")
        return False
    
    # Define the required environment variables based on .env_example
    required_variables = [
        # CloudFront/CDN Settings
        'CDN_DOMAIN',
        'CDN_DISTRIBUTION_ID',
        
        # Django Secret Keys
        'DJANGO_SECRET_KEY_DEV',
        'DJANGO_SECRET_KEY_PROD',
        'DJANGO_SECRET_KEY_STAGE',
        
        # Lightsail Credentials
        'LIGHTSAIL_USER_ACCESS_KEY',
        'LIGHTSAIL_USER_SECRET',
        
        # AWS/S3 Credentials
        'S3_USER_ACCESS_KEY',
        'S3_USER_SECRET',
        'S3_STORAGE_BUCKET',
        'S3_REGION'
    ]
    
    # Log what we're checking for
    print(f"🔍 Checking for {len(required_variables)} required environment variables...")
    
    # Check if the variables are in the secret but not set in environment
    in_secret_not_in_env = [var for var in required_variables if 
                          var in secret_dict and not os.environ.get(var)]
    
    if in_secret_not_in_env:
        print(f"⚠️ Found {len(in_secret_not_in_env)} variables in secret but not in environment: "
              f"{', '.join(in_secret_not_in_env)}")
    
    missing_variables = []
    
    # Check each required variable
    for var in required_variables:
        if not os.environ.get(var):
            missing_variables.append(var)
            print(f"❌ Missing environment variable: {var}")
    
    if missing_variables:
        print(f"❌ Missing {len(missing_variables)} required environment variables")
        return False
    else:
        print("✅ All required environment variables are set")
        return True
    
def get_aws_credentials() -> Dict[str, str]:
    """Get AWS credentials from environment variables."""
    return {
        'access_key': os.environ.get('S3_USER_ACCESS_KEY'),
        'secret_key': os.environ.get('S3_USER_SECRET'),
        'region': os.environ.get('S3_REGION', 'us-west-2')
    }

def get_aws_secrets(secret_name: str = "laszershow/combined") -> Dict[str, str]:
    """
    Retrieve secrets from AWS Secrets Manager.
    
    Args:
        secret_name: Name of the secret in AWS Secrets Manager
        
    Returns:
        Dictionary containing all the secret key-value pairs
    """
    # Create a Secrets Manager client
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=os.environ.get('AWS_REGION', 'us-west-2')
    )
    
    try:
        get_secret_value_response = client.get_secret_value(
            SecretId=secret_name
        )
        
        if 'SecretString' in get_secret_value_response:
            return json.loads(get_secret_value_response['SecretString'])
        else:
            raise Exception("Binary secrets not supported")
            
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        raise Exception(f"AWS Secrets Manager error ({error_code}): {str(e)}")

@contextlib.contextmanager
def load_environment_secrets(env: Union[str, Dict] = "prod") -> Generator[Dict[str, str], None, None]:
    """
    Context manager to load secrets from AWS Secrets Manager and set as environment variables.
    
    Args:
        env: Environment name (dev, staging, prod) or environment config dictionary
        
    Yields:
        Dictionary of loaded secrets
    """
    # Validate environment
    config = validate_env(env)
    
    # Store original environment values to restore later
    original_values = {}
    loaded_secrets = {}
    
    try:
        # Get secrets from AWS Secrets Manager
        secrets = get_aws_secrets()
        loaded_secrets = secrets.copy()
        
        # Set secrets as environment variables
        for key, value in secrets.items():
            # Save original value if it exists
            if key in os.environ:
                original_values[key] = os.environ[key]
            else:
                original_values[key] = None
                
            # Set the new value from secrets
            os.environ[key] = str(value)
        
        # Set DJANGO_SETTINGS_MODULE based on environment
        settings_module = f"laszershow.settings.{config['settings']}"
        os.environ['DJANGO_SETTINGS_MODULE'] = settings_module
        
        # Yield the secrets dictionary for direct access
        yield loaded_secrets
        
    finally:
        # Restore original environment variables
        for key in loaded_secrets.keys():
            if key in original_values:
                if original_values[key] is None:
                    if key in os.environ:
                        del os.environ[key]
                else:
                    os.environ[key] = original_values[key]

def get_boto3_client(service_name: str, env: Union[str, Dict] = "prod") -> Optional[boto3.client]:
    """
    Get a boto3 client for the specified AWS service using environment credentials.
    
    Args:
        service_name: AWS service name (e.g., 's3', 'cloudfront')
        env: Environment name (dev, staging, prod) or environment config dictionary
        
    Returns:
        Boto3 client or None if credentials are not available
    """
    try:
        with load_environment_secrets(env):
            creds = get_aws_credentials()
            
            if not creds['access_key'] or not creds['secret_key']:
                print(f"❌ AWS credentials not available for {service_name} client")
                return None
                
            session = boto3.session.Session(
                aws_access_key_id=creds['access_key'],
                aws_secret_access_key=creds['secret_key'],
                region_name=creds['region']
            )
            
            return session.client(service_name)
    except Exception as e:
        print(f"❌ Error creating {service_name} client: {str(e)}")
        return None

def verify_environment_variables(required_vars: List[str]) -> Dict[str, Any]:
    """
    Verify that required environment variables are set.
    
    Args:
        required_vars: List of required environment variable names
        
    Returns:
        Dictionary with verification results
    """
    result = {
        "keys_checked": [],
        "keys_set": [],
        "keys_unset": [],
        "total_set": 0,
        "total_unset": 0,
        "is_complete": True
    }
    
    for var_name in required_vars:
        var_value = os.environ.get(var_name)
        var_info = {"name": var_name, "value": var_value}
        
        result["keys_checked"].append(var_info)
        
        if var_value:
            result["keys_set"].append(var_info)
            result["total_set"] += 1
        else:
            result["keys_unset"].append(var_info)
            result["total_unset"] += 1
            result["is_complete"] = False
    
    return result

def verify_cloudfront(distribution_id: str) -> bool:
    """
    Verify CloudFront configuration.
    
    Args:
        distribution_id: CloudFront distribution ID
        
    Returns:
        True if CloudFront is properly configured, False otherwise
    """
    if not distribution_id:
        print("⚠️ CloudFront distribution ID not provided")
        return False
        
    try:
        creds = get_aws_credentials()
        cloudfront = boto3.client('cloudfront',
            aws_access_key_id=creds['access_key'],
            aws_secret_access_key=creds['secret_key'],
            region_name=creds['region']
        )
        
        cloudfront.get_distribution(Id=distribution_id)
        print(f"✅ Successfully connected to CloudFront distribution: {distribution_id}")
        return True
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        print(f"❌ CloudFront Error ({error_code}): {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error connecting to CloudFront: {str(e)}")
        return False

def verify_s3_bucket(bucket_name: str) -> bool:
    """
    Verify S3 bucket configuration.
    
    Args:
        bucket_name: S3 bucket name
        
    Returns:
        True if S3 bucket is properly configured, False otherwise
    """
    if not bucket_name:
        print("❌ S3 bucket name not provided")
        return False
        
    try:
        creds = get_aws_credentials()
        s3 = boto3.client('s3',
            aws_access_key_id=creds['access_key'],
            aws_secret_access_key=creds['secret_key'],
            region_name=creds['region']
        )
        
        # Check if bucket exists
        s3.head_bucket(Bucket=bucket_name)
        print(f"✅ Successfully connected to S3 bucket: {bucket_name}")
        return True
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        print(f"❌ S3 Error ({error_code}): {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error connecting to S3: {str(e)}")
        return False

def guess_content_type(file_path: str) -> str:
    """Guess the content type of a file based on its extension."""
    content_type, _ = mimetypes.guess_type(file_path)
    return content_type or 'application/octet-stream'

def get_docker_image_name(env_config: Dict) -> str:
    """
    Get the Docker image name for a specific environment.
    
    Args:
        env_config: Environment configuration dictionary
        
    Returns:
        Docker image name with tag
    """
    return env_config.get("tag", "laszershow:latest")

def write_secrets_to_github_env() -> bool:
    """
    Retrieve secrets from AWS Secrets Manager and write them to GitHub environment file.
    
    Returns:
        True if secrets were successfully written, False otherwise
    """
    if 'GITHUB_ENV' not in os.environ:
        print("⚠️ Not running in GitHub Actions environment")
        return False
        
    try:
        # Get secrets from AWS Secrets Manager
        secrets = get_aws_secrets()
        
        # Write secrets to GitHub environment file
        github_env_path = os.environ['GITHUB_ENV']
        with open(github_env_path, 'a') as f:
            for key, value in secrets.items():
                f.write(f"{key}={value}\n")
                
        print(f"✅ Successfully wrote {len(secrets)} secrets to GitHub environment")
        return True
    except Exception as e:
        print(f"❌ Error writing secrets to GitHub environment: {str(e)}")
        return False