
# Laszershow Web Application

A Django-based web application for Laszershow.com, utilizing AWS infrastructure and CDN for static asset delivery.

## Overview

This project implements a modern web application with Django backend and optimized frontend asset delivery through CloudFront CDN. The application is designed to run in Docker containers with different configurations for development, staging, and production environments.

## Environment Setup

### Prerequisites
- Python 3.9+
- Docker and Docker Compose
- AWS CLI configured with appropriate credentials
- Node.js and npm (for frontend asset building)

### Environment Variables
Required environment variables for different environments are stored in `.env.dev`, `.env.staging`, and `.env.prod` files. Key variables include:

- `DJANGO_SECRET_KEY`: Secret key for Django security
- `S3_USER_ACCESS_KEY`: IAM user access key with S3 permissions
- `S3_USER_SECRET`: IAM user secret key with S3 permissions
- `S3_STORAGE_BUCKET`: S3 bucket name for static assets
- `S3_REGION`: AWS region (defaults to us-west-2)
- `CDN_DOMAIN`: CloudFront distribution domain
- `CDN_DISTRIBUTION_ID`: CloudFront distribution ID for cache invalidation

## Development Resources

The `dev_resources` directory contains helpful files for development and deployment:

### AWS Configuration
- [`dev_resources/aws/s3_bucket_policy.json`](file:///dev_resources/aws/s3_bucket_policy.json) - Example S3 bucket policy for static assets
- [`dev_resources/aws/cloudfront_config.json`](file:///dev_resources/aws/cloudfront_config.json) - CloudFront distribution configuration

### Docker Configuration
- [`dev_resources/docker/nginx.conf`](file:///dev_resources/docker/nginx.conf) - Nginx configuration for production deployments
- [`dev_resources/docker/entrypoint.sh`](file:///dev_resources/docker/entrypoint.sh) - Docker container entrypoint script

### CI/CD Templates
- [`dev_resources/github/workflow_templates/deploy.yml`](file:///dev_resources/github/workflow_templates/deploy.yml) - GitHub Actions workflow template for deployment
- [`dev_resources/github/workflow_templates/test.yml`](file:///dev_resources/github/workflow_templates/test.yml) - GitHub Actions workflow template for testing

### Local Development Tools
- [`dev_resources/scripts/reset_local_db.sh`](file:///dev_resources/scripts/reset_local_db.sh) - Script to reset local development database
- [`dev_resources/scripts/seed_test_data.py`](file:///dev_resources/scripts/seed_test_data.py) - Python script to seed test data

## CDN Architecture

This project uses a CloudFront CDN backed by S3 for static file serving in production and staging environments:

### Environment-Specific Configuration

- **Production & Staging**: Use the same CDN with identical static assets
  - Files are collected to a `staticfiles` directory
  - The directory structure is mirrored in the S3 bucket
  - CloudFront serves as the CDN layer for the S3 bucket
  
- **Development**: Uses Django's debug mode to serve static files locally
  - No CDN/S3 integration in development (cost-effective)
  - Static files are served directly by Django

### Deployment Process

1. Static assets are collected to the `staticfiles` directory via `python manage.py collectstatic`
2. Files are uploaded to S3 using the configured AWS credentials
3. CloudFront cache is invalidated to ensure the latest assets are served
4. Static files are intentionally excluded from the Django container image to reduce size

## Development Workflow

### Local Development
```bash
# Build and start the development containers
docker-compose up -d

# Run migrations
docker-compose exec web python manage.py migrate

# Create a superuser
docker-compose exec web python manage.py createsuperuser
```

### Task Management
This project uses Invoke for task management. Common tasks include:

```bash
# Verify environment secrets
inv verify-secrets

# Deploy static assets to CDN
inv deploy-cdn

# Run tests
inv test

# Build Docker image
inv build --env=prod
```

## Deployment

### CDN Deployment
Deploy static assets to the CDN before deploying the application:

```bash
inv deploy-cdn --env=prod
```

### Application Deployment
Deploy the application to the target environment:

```bash
inv deploy --env=prod
```

### GitHub Actions
The project includes GitHub Actions workflows for automated testing and deployment. When code is pushed to the main branch, it automatically:

1. Runs tests
2. Deploys static assets to the CDN
3. Builds and deploys the Docker container

## License

This project is proprietary and confidential. Unauthorized copying, transfer, or reproduction of the contents is strictly prohibited.
```

This updated README now includes comprehensive information about the `dev_resources` directory with hyperlinks to each file, organized by category. I've also maintained and enhanced the existing sections about the CDN architecture and development workflow.

Would you like me to make any further adjustments to this README?