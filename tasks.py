from invoke import task
import os
import inspect

# Environment configuration
ENV_OPTIONS = {
    "dev": {
        "dockerfile": "Dockerfile",
        "tag": "laszershow:dev",
        "env_file": ".env.dev",
        "port_mapping": "8000:8000",
        "settings": "development"
    },
    "staging": {
        "dockerfile": "Dockerfile",
        "tag": "laszershow:staging",
        "env_file": ".env.staging",
        "port_mapping": "8000:8000",
        "settings": "staging"
    },
    "prod": {
        "dockerfile": "Dockerfile.prod",
        "tag": "laszershow:prod",
        "env_file": ".env.prod",
        "port_mapping": "80:8000",
        "port_mapping": "443:8000",
        "settings": "production"
    }
}

# Helper functions
def validate_env(env):
    """Validate environment name"""
    if env not in ENV_OPTIONS:
        valid_envs = ", ".join(ENV_OPTIONS.keys())
        raise ValueError(f"Environment '{env}' not recognized. Use one of: {valid_envs}")
    return ENV_OPTIONS[env]

# Django tasks
@task
def list_tasks(c):
    """List all available invoke tasks with their descriptions."""
    import inspect
    from invoke import Task
    
    # Current module for self-inspection
    current_module = inspect.getmodule(list_tasks)
    
    print("\n=== Available Tasks ===\n")
    
    # Get all functions that are Invoke Task objects
    for name, func in inspect.getmembers(current_module):
        if isinstance(func, Task):
            # Extract the docstring (description)
            description = func.__doc__ or "No description available"
            print(f"• {name}: {description}")
    
    print("\nRun tasks with: python -m invoke <task_name> [options]")

@task
def runserver(c, env="dev", port=None):
    """Run the Django development server with specified settings and optional port."""
    config = validate_env(env)
    cmd = f"python manage.py runserver"
    
    # Add port parameter if provided
    if port:
        cmd += f" 127.0.0.1:{port}"
    
    cmd += f" --settings=laszershow.settings.{config['settings']}"
    c.run(cmd)

@task
def test(c, app="", env="dev"):
    """Run tests, optionally for a specific app."""
    config = validate_env(env)
    cmd = f"python manage.py test --settings=laszershow.settings.{config['settings']}"
    if app:
        cmd += f" {app}"
    c.run(cmd)

@task
def test_with_coverage(c, app="", env="dev", html=False):
    """Run tests with coverage report, optionally for a specific app."""
    config = validate_env(env)
    cmd = f"python -m pytest --cov={app or '.'}"
    
    if html:
        cmd += " --cov-report=html"
    else:
        cmd += " --cov-report=term"
        
    cmd += f" --settings=laszershow.settings.{config['settings']}"
    if app and app != '.':
        cmd += f" {app}"
    c.run(cmd)

@task
def test_all(c, env="dev", html=False):
    """Run all tests (Django and pytest) with unified coverage report."""
    config = validate_env(env)
    
    # Run coverage with pytest collecting
    cmd = f"python -m coverage run -m pytest"
    
    # Add Django test runner to pick up Django-specific tests
    cmd += f" && python -m coverage run -a manage.py test --settings=laszershow.settings.{config['settings']}"
    
    # Generate the coverage report
    if html:
        cmd += " && python -m coverage html"
    else:
        cmd += " && python -m coverage report"
        
    c.run(cmd)

@task
def migrate(c, env="dev"):
    """Run database migrations."""
    config = validate_env(env)
    c.run(f"python manage.py migrate --settings=laszershow.settings.{config['settings']}")

@task
def makemigrations(c, app="", env="dev"):
    """Make migrations, optionally for a specific app."""
    config = validate_env(env)
    cmd = f"python manage.py makemigrations --settings=laszershow.settings.{config['settings']}"
    if app:
        cmd += f" {app}"
    c.run(cmd)

@task
def collectstatic(c, env="dev"):
    """Collect static files."""
    config = validate_env(env)
    c.run(f"python manage.py collectstatic --noinput --settings=laszershow.settings.{config['settings']}")

# Docker tasks
@task
def docker_build(c, env="dev", no_cache=False):
    """Build Docker image for specified environment (dev, staging, prod)."""
    config = validate_env(env)
    
    # Build the basic command
    cmd = f"docker build -t {config['tag']} -f {config['dockerfile']}"
    
    # Add build args to explicitly set the Django settings module
    cmd += f" --build-arg DJANGO_SETTINGS_MODULE=laszershow.settings.{config['settings']}"
    
    # Add no-cache option if specified
    if no_cache:
        cmd += " --no-cache"
    
    # Add the build context
    cmd += " ."
    
    # Run the command
    c.run(cmd)

@task
def docker_run(c, env="dev", detach=False):
    """Run Docker container for specified environment (dev, staging, prod)."""
    config = validate_env(env)
    cmd = f"docker run -p {config['port_mapping']}"
    
    # Add environment file if it exists
    if os.path.exists(config['env_file']):
        cmd += f" --env-file {config['env_file']}"
    
    # Explicitly set the Django settings module
    cmd += f" -e DJANGO_SETTINGS_MODULE=laszershow.settings.{config['settings']}"
    
    if detach:
        cmd += " -d"
    else:
        cmd += " --rm"
        
    cmd += f" {config['tag']}"
    
    print(f"Running Docker container for {env} environment...")
    c.run(cmd)

@task
def docker_stop(c, env="dev"):
    """Stop running Docker container for specified environment."""
    config = validate_env(env)
    
    # Find container ID based on image tag
    print(f"Stopping container with image {config['tag']}...")
    c.run(f"docker ps -q --filter ancestor={config['tag']} | xargs -r docker stop")

@task
def docker_clean(c, env="dev", volumes=False):
    """Clean Docker resources for specified environment."""
    config = validate_env(env)
    
    # Stop containers using the image
    docker_stop(c, env)
    
    # Remove image
    print(f"Removing Docker image {config['tag']}...")
    c.run(f"docker rmi {config['tag']}", warn=True)
    
    if volumes:
        print("Removing unused volumes...")
        c.run("docker volume prune -f")

@task
def docker_logs(c, env="dev", follow=False):
    """View logs for running container in specified environment."""
    config = validate_env(env)
    
    # Find container ID based on image tag
    cmd = f"docker ps -q --filter ancestor={config['tag']} | xargs -r docker logs"
    if follow:
        cmd += " -f"
    
    c.run(cmd)

@task
def docker_shell(c, env="dev"):
    """Get a shell inside the running container for specified environment."""
    config = validate_env(env)
    
    # Find container ID and exec into it
    c.run(f"docker ps -q --filter ancestor={config['tag']} | xargs -r docker exec -it /bin/bash || echo 'No running container found'")

@task
def compose(c, command="up", env="dev", detach=False):
    """Run Docker Compose commands with environment config."""
    config = validate_env(env)
    
    compose_file = f"docker-compose.{env}.yml"
    if not os.path.exists(compose_file):
        compose_file = "docker-compose.yml"
        print(f"Using default docker-compose.yml file...")
    
    cmd = f"docker-compose -f {compose_file}"
    
    if command == "up":
        cmd += " up"
        if detach:
            cmd += " -d"
    elif command == "down":
        cmd += " down"
    elif command == "build":
        cmd += " build"
    else:
        cmd += f" {command}"
    
    c.run(cmd)

@task
def setup_env(c, env="dev"):
    """Set up environment files for Docker deployment."""
    config = validate_env(env)
    env_file = config["env_file"]
    settings = config["settings"]
    
    if not os.path.exists(env_file):
        print(f"Creating {env_file} template...")
        with open(env_file, 'w') as f:
            f.write(f"# Environment variables for {env} environment\n")
            f.write(f"DJANGO_SETTINGS_MODULE=laszershow.settings.{settings}\n")
            
            if env == "dev" or env == "staging":
                f.write("LASZERSHOW_DJANGO_DEV_KEY=your_dev_key_here\n")
            elif env == "prod":
                f.write("LASZERSHOW_DJANGO_PROD_KEY=your_prod_key_here\n")
        
        print(f"Created {env_file}. Please edit it with your actual settings.")
    else:
        print(f"{env_file} already exists.")

# Combined tasks
@task
def runLocal(c, env="dev", rebuild=False):
    """Build and run the Docker container locally with specified environment settings."""
    if rebuild:
        docker_build(c, env=env, no_cache=True)
    else:
        docker_build(c, env=env)
    
    docker_run(c, env=env)