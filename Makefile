# Laszershow.com Makefile
# Provides convenient commands for local development and testing

# Define colors for better readability
GREEN := \033[0;32m
YELLOW := \033[0;33m
BLUE := \033[0;36m
RED := \033[0;31m
RESET := \033[0m

# Project settings
PROJECT_NAME = laszershow
LOCAL_PORT = 8000
DOCKER_IMAGE = $(PROJECT_NAME):local

# Default target
.PHONY: help
help:
	@echo "$(BLUE)Laszershow.com Development Commands$(RESET)"
	@echo ""
	@echo "$(YELLOW)Local Development:$(RESET)"
	@echo "  $(GREEN)make install$(RESET)        Install dependencies"
	@echo "  $(GREEN)make dev$(RESET)            Run Django development server"
	@echo "  $(GREEN)make test$(RESET)           Run tests"
	@echo "  $(GREEN)make lint$(RESET)           Run linting checks"
	@echo "  $(GREEN)make migrations$(RESET)     Create database migrations"
	@echo "  $(GREEN)make migrate$(RESET)        Apply database migrations"
	@echo "  $(GREEN)make collectstatic$(RESET)  Collect static files"
	@echo "  $(GREEN)make shell$(RESET)          Start Django shell"
	@echo ""
	@echo "$(YELLOW)Docker Commands:$(RESET)"
	@echo "  $(GREEN)make docker-build$(RESET)   Build Docker image for local testing"
	@echo "  $(GREEN)make docker-run$(RESET)     Run the application in Docker"
	@echo "  $(GREEN)make docker-stop$(RESET)    Stop the running Docker container"
	@echo "  $(GREEN)make docker-clean$(RESET)   Remove Docker container and image"
	@echo ""
	@echo "$(YELLOW)Database:$(RESET)"
	@echo "  $(GREEN)make db-backup$(RESET)      Backup the local database"
	@echo "  $(GREEN)make db-restore$(RESET)     Restore the local database from backup"
	@echo ""

# Development environment setup
.PHONY: install
install:
	@echo "$(BLUE)Installing dependencies...$(RESET)"
	pip install -r requirements.txt
	@echo "$(GREEN)Dependencies installed successfully.$(RESET)"

# Run Django development server
.PHONY: dev
dev:
	@echo "$(BLUE)Starting Django development server...$(RESET)"
	python manage.py runserver 0.0.0.0:$(LOCAL_PORT)

# Run tests
.PHONY: test
test:
	@echo "$(BLUE)Running tests...$(RESET)"
	python manage.py test

# Run linting
.PHONY: lint
lint:
	@echo "$(BLUE)Running linting...$(RESET)"
	flake8 .
	# Add more linting tools as needed

# Database commands
.PHONY: migrations migrate
migrations:
	@echo "$(BLUE)Creating migrations...$(RESET)"
	python manage.py makemigrations

migrate:
	@echo "$(BLUE)Applying migrations...$(RESET)"
	python manage.py migrate

# Static files
.PHONY: collectstatic
collectstatic:
	@echo "$(BLUE)Collecting static files...$(RESET)"
	python manage.py collectstatic --noinput

# Django shell
.PHONY: shell
shell:
	@echo "$(BLUE)Starting Django shell...$(RESET)"
	python manage.py shell

# Docker commands
.PHONY: docker-build docker-run docker-stop docker-clean
docker-build:
	@echo "$(BLUE)Building Docker image...$(RESET)"
	docker build -t $(DOCKER_IMAGE) .
	@echo "$(GREEN)Docker image built: $(DOCKER_IMAGE)$(RESET)"

docker-run: docker-build
	@echo "$(BLUE)Running Docker container...$(RESET)"
	docker run -d --name $(PROJECT_NAME)-container -p $(LOCAL_PORT):$(LOCAL_PORT) $(DOCKER_IMAGE)
	@echo "$(GREEN)Container started at http://localhost:$(LOCAL_PORT)$(RESET)"

docker-stop:
	@echo "$(BLUE)Stopping Docker container...$(RESET)"
	-docker stop $(PROJECT_NAME)-container
	-docker rm $(PROJECT_NAME)-container

docker-clean: docker-stop
	@echo "$(BLUE)Removing Docker image...$(RESET)"
	-docker rmi $(DOCKER_IMAGE)
	@echo "$(GREEN)Docker cleanup completed.$(RESET)"

# Database backup/restore
.PHONY: db-backup db-restore
db-backup:
	@echo "$(BLUE)Backing up database...$(RESET)"
	@mkdir -p backups
	python manage.py dumpdata --exclude auth.permission --exclude contenttypes > backups/db-backup-$$(date +%Y%m%d-%H%M%S).json
	@echo "$(GREEN)Database backup created in backups/ directory.$(RESET)"

db-restore:
	@if [ -z "$(BACKUP_FILE)" ]; then \
		echo "$(RED)Error: No backup file specified. Use BACKUP_FILE=path/to/backup.json$(RESET)"; \
		exit 1; \
	fi
	@echo "$(BLUE)Restoring database from $(BACKUP_FILE)...$(RESET)"
	python manage.py loaddata $(BACKUP_FILE)
	@echo "$(GREEN)Database restored successfully.$(RESET)"