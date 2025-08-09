from invoke import task

@task
def runLocal(c):
    """
    Build and run the Docker container locally.
    """
    c.run("docker build -t laszershow .")
    c.run("docker run -p 8000:8000 --rm laszershow")