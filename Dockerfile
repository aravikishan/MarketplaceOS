# MarketplaceOS Dockerfile
FROM python:3.12-slim

LABEL maintainer="MarketplaceOS"
LABEL description="E-commerce marketplace backend"

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create instance directory for SQLite
RUN mkdir -p instance

# Expose the application port
EXPOSE 8021

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8021/api/health')" || exit 1

# Run the application
CMD ["python", "app.py"]
