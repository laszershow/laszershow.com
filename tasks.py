from invoke import task

@task
def runserver(c, settings="development"):
    """Run the Django development server with specified settings."""
    c.run(f"python manage.py runserver --settings=laszershow.settings.{settings}")

@task
def test(c, app=""):
    """Run tests, optionally for a specific app."""
    cmd = "python manage.py test"
    if app:
        cmd += f" {app}"
    c.run(cmd)

@task
def migrate(c):
    """Run database migrations."""
    c.run("python manage.py migrate")

@task
def makemigrations(c, app=""):
    """Make migrations, optionally for a specific app."""
    cmd = "python manage.py makemigrations"
    if app:
        cmd += f" {app}"
    c.run(cmd)

@task
def runLocal(c):
    """Build and run the Docker container locally."""
    c.run("docker build -t laszershow .")
    c.run("docker run -p 8000:8000 --rm laszershow")

@task
def collectstatic(c):
    """Collect static files."""
    c.run("python manage.py collectstatic --noinput")