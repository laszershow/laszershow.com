# Configuration variables
PROJECT_NAME = laszershow
VENV_NAME = venv
AWS_REGION = us-west-2
AWS_ACCOUNT_ID = $(shell aws sts get-caller-identity --query Account --output text)

# Version control - default to 0.1.0 if not specified
VERSION ?= 0.0.1

# Color definitions
BOLD = \033[1m
GREEN = \033[32m
YELLOW = \033[33m
RED = \033[31m
CYAN = \033[36m
RESET = \033[0m

# Default target
.PHONY: help
help:
	@echo "$(BOLD)laszershow.com Project Makefile$(RESET)"
	@echo ""
	@echo "$(BOLD)TARGETS:$(RESET)"
	@echo "  $(CYAN)make setup$(RESET)                           Create virtual environment and install dependencies"
	@echo "  $(CYAN)make run$(RESET)                             Run the development server"
	@echo "  $(CYAN)make test$(RESET)                            Run tests"
	@echo "  $(CYAN)make collectstatic$(RESET)                   Collect static files"
	@echo "  $(CYAN)make migrate$(RESET)                         Apply database migrations"
	@echo "  $(CYAN)make makemigrations$(RESET)                  Create new migrations"
	@echo "  $(CYAN)make shell$(RESET)                           Open Django shell"
	@echo "  $(CYAN)make build$(RESET) [VERSION=x.y.z]           Build deployment package with specified version"
	@echo "  $(CYAN)make deploy-staging$(RESET) [VERSION=x.y.z]  Deploy to staging environment"
	@echo "  $(CYAN)make deploy-prod$(RESET) [VERSION=x.y.z]     Deploy to production environment"
	@echo "  $(CYAN)make clean$(RESET)                           Clean up build artifacts"
	@echo "  $(CYAN)make check-version$(RESET) [VERSION=x.y.z]   Check if version exists in deployment registry"
	@echo "  $(CYAN)make suggest-version$(RESET)                 Suggest next version based on deployed versions"
	@echo ""
	@echo "Current VERSION: $(YELLOW)$(VERSION)$(RESET)"

# Setup virtual environment and install dependencies
.PHONY: setup
setup:
	@echo "$(CYAN)Setting up virtual environment...$(RESET)"
	python3 -m venv $(VENV_NAME)
	@echo "$(CYAN)Installing dependencies...$(RESET)"
	./$(VENV_NAME)/bin/pip install -r requirements.txt
	@echo "$(GREEN)Setup complete!$(RESET)"

# Run the development server
.PHONY: run
run:
	@echo "$(CYAN)Starting development server...$(RESET)"
	./$(VENV_NAME)/bin/python manage.py runserver

# Run tests
.PHONY: test
test:
	@echo "$(CYAN)Running tests...$(RESET)"
	./$(VENV_NAME)/bin/python manage.py test
	@echo "$(GREEN)Tests completed$(RESET)"

# Collect static files
.PHONY: collectstatic
collectstatic:
	@echo "$(CYAN)Collecting static files...$(RESET)"
	./$(VENV_NAME)/bin/python manage.py collectstatic --noinput
	@echo "$(GREEN)Static files collected$(RESET)"

# Apply migrations
.PHONY: migrate
migrate:
	@echo "$(CYAN)Applying migrations...$(RESET)"
	./$(VENV_NAME)/bin/python manage.py migrate
	@echo "$(GREEN)Migrations applied$(RESET)"

# Create migrations
.PHONY: makemigrations
makemigrations:
	@echo "$(CYAN)Creating migrations...$(RESET)"
	./$(VENV_NAME)/bin/python manage.py makemigrations
	@echo "$(GREEN)Migrations created$(RESET)"

# Open Django shell
.PHONY: shell
shell:
	@echo "$(CYAN)Opening Django shell...$(RESET)"
	./$(VENV_NAME)/bin/python manage.py shell_plus

# Check if version exists in deployment registry
.PHONY: check-version
check-version:
	@echo "$(CYAN)Checking if version $(VERSION) already exists...$(RESET)"
	@if [ -f "deployments/$(VERSION).zip" ]; then \
		echo "$(RED)ERROR: Version $(VERSION) already exists locally$(RESET)"; \
		echo "$(YELLOW)Use 'make suggest-version' to get the next available version$(RESET)"; \
		exit 1; \
	else \
		echo "$(GREEN)Version $(VERSION) is available$(RESET)"; \
	fi

# Suggest next version based on existing versions
.PHONY: suggest-version
suggest-version:
	@echo "$(CYAN)Checking existing versions...$(RESET)"
	@mkdir -p deployments
	@if [ ! "$$(ls -A deployments/*.zip 2>/dev/null)" ]; then \
		echo "$(YELLOW)No existing versions found. Suggested version: 0.1.0$(RESET)"; \
	else \
		latest_version=$$(ls -v deployments/*.zip | tail -1 | sed 's/deployments\///' | sed 's/.zip//'); \
		major=$$(echo $$latest_version | cut -d. -f1); \
		minor=$$(echo $$latest_version | cut -d. -f2); \
		patch=$$(echo $$latest_version | cut -d. -f3); \
		new_patch=$$((patch + 1)); \
		echo "$(YELLOW)Latest version: $$latest_version$(RESET)"; \
		echo "$(GREEN)Suggested next version: $$major.$$minor.$$new_patch$(RESET)"; \
	fi

# Build deployment package
.PHONY: build
build: check-version collectstatic
	@echo "$(CYAN)Building deployment package version $(VERSION)...$(RESET)"
	@mkdir -p deployments
	@zip -r deployments/$(VERSION).zip . -x "*.git*" "$(VENV_NAME)/*" "node_modules/*" "*.zip" "deployments/*"
	@echo "$(GREEN)Built package: deployments/$(VERSION).zip$(RESET)"

# Deploy to staging environment
.PHONY: deploy-staging
deploy-staging: build
	@echo "$(CYAN)Deploying version $(VERSION) to staging...$(RESET)"
	@echo "$(YELLOW)Setting environment variables for staging deployment...$(RESET)"
	export DJANGO_SETTINGS_MODULE=laszershow.settings.staging
	@echo "$(YELLOW)Deploying to staging server...$(RESET)"
	# Add your staging deployment commands here
	@echo "$(GREEN)Deployed version $(VERSION) to staging$(RESET)"

# Deploy to production environment
.PHONY: deploy-prod
deploy-prod: build
	@echo "$(CYAN)Deploying version $(VERSION) to production...$(RESET)"
	@echo "$(YELLOW)Setting environment variables for production deployment...$(RESET)"
	export DJANGO_SETTINGS_MODULE=laszershow.settings.production
	@echo "$(YELLOW)Deploying to production server...$(RESET)"
	# Add your production deployment commands here
	@echo "$(GREEN)Deployed version $(VERSION) to production$(RESET)"

# Clean up build artifacts
.PHONY: clean
clean:
	@echo "$(CYAN)Cleaning up build artifacts...$(RESET)"
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name "*.pyo" -delete
	@find . -type f -name "*.pyd" -delete
	@find . -type f -name ".DS_Store" -delete
	@find . -type d -name "*.egg-info" -exec rm -rf {} +
	@find . -type d -name "*.egg" -exec rm -rf {} +
	@find . -type d -name ".pytest_cache" -exec rm -rf {} +
	@find . -type d -name ".coverage" -exec rm -rf {} +
	@find . -type d -name "htmlcov" -exec rm -rf {} +
	@find . -type d -name ".tox" -exec rm -rf {} +
	@echo "$(GREEN)Cleanup complete$(RESET)"

# Comprehensive development setup
.PHONY: dev-setup
dev-setup: setup migrate
	@echo "$(GREEN)Development environment setup complete!$(RESET)"
	@echo "$(YELLOW)Run 'make run' to start the development server$(RESET)"`