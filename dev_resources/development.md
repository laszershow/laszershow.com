# Development Guidelines

## Code Style & Standards
- Functional programming approach preferred
- DRY (Don't Repeat Yourself) principles
- Type hinting required for all function arguments and return values
- Black for code formatting
- Flake8 for linting

## Local Development Setup
[Instructions for setting up the development environment]

## Development Workflow
1. Feature branch creation
2. Local testing
3. Pull request
4. Code review
5. Merge to main

## Task Automation
Invoke (`tasks.py`) is used for automating common development tasks:

| Command | Description |
|---------|-------------|
| `inv develop` | Sets up local development environment |
| `inv test` | Runs test suite |
| `inv deploy-cdn` | Deploys static assets to the CDN |
| `inv verify-secrets` | Verifies required secrets are available |

## Environment Variables
[List of required environment variables and their purposes]