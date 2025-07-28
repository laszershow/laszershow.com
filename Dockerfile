# Use an official Python runtime as a parent image
FROM python:3.10.14-slim-bookworm

# Update system packages to reduce vulnerabilities
RUN apt-get update && \
	apt-get dist-upgrade -y && \
	apt-get install --no-install-recommends -y gcc && \
	apt-get clean && \
	rm -rf /var/lib/apt/lists/*

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set work directory
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy project files
COPY . .

# Expose port (change if your app uses a different port)
EXPOSE 8000

# Default command (change if you use gunicorn or another server)
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]