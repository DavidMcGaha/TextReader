# Use official Python runtime as base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies for audio processing
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsndfile1 \
    espeak \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY setup.py .
COPY textreader/ textreader/
COPY README.md .

# Install the package
RUN pip install -e .

# Create directories for user data
RUN mkdir -p /data/library /data/config

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV TEXTREADER_DATA_DIR=/data

# Azure Web Apps uses PORT environment variable
ENV PORT=8000

# Authentication (set via Azure Portal or docker-compose)
# ENV AUTH_ENABLED=true
# ENV AUTH_USERNAME=admin
# ENV AUTH_PASSWORD=changeme

# Expose port (Azure will override this)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:${PORT}/api/health', timeout=2)"

# Run the application
CMD python -m textreader.web.startup
