# Project Architecture

## Overview
This Django-based web application is deployed to AWS Lightsail containers using Docker. Static assets are served via a separate CDN using S3 and CloudFront. Currently using SQLite for the database with plans to migrate to AWS RDS.

## Architecture Diagram
[Include a simple diagram showing the relationships between components]

## Components

### Web Application (Django)
- Containerized using Docker
- Deployed to AWS Lightsail
- Core application logic and dynamic content generation

### Content Delivery Network (CDN)
- AWS S3 bucket for static asset storage
- CloudFront for edge caching and distribution
- Separate deployment pipeline from the main application

### Database
- Currently: SQLite (internal)
- Future: AWS RDS (planned migration)

### Secret Management
- AWS Secrets Manager for all environment variables
- IAM user with limited permissions for secrets access
- GitHub Actions secrets for CI/CD access

## Deployment Workflows
[Detailed explanation of deployment processes]