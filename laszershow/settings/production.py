# settings/production.py
import os
import boto3
from botocore.exceptions import ClientError
from .base import *

DEBUG = False

# Get AWS credentials from environment variables
AWS_ACCESS_KEY_ID = os.environ.get('LASZERSHOW_ACCESS_KEY')
AWS_SECRET_ACCESS_KEY = os.environ.get('LASZERSHOW_SECRET_KEY')
AWS_SESSION_TOKEN = os.environ.get('AWS_SESSION_TOKEN', None)

# Only try to get secrets if credentials are provided
if AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY:
    try:
        session = boto3.session.Session(
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            aws_session_token=AWS_SESSION_TOKEN
        )
        client = session.client('secretsmanager')
        response = client.get_secret_value(SecretId='prod/laszershow')
        # Process secret...
    except ClientError as e:
        # Handle error or fall back to environment variables
        print(f"Error accessing AWS Secrets: {e}")
        SECRET_KEY = os.environ.get('SECRET_KEY')
else:
    # Fallback to environment variables
    SECRET_KEY = os.environ.get('SECRET_KEY')

ALLOWED_HOSTS = ['your-production-domain.com']