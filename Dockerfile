FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies (curl for healthchecks if needed, build-essential for some python libs)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file first for caching
COPY requirements.txt ./

# Upgrade pip and install dependencies with timeout settings
RUN pip install --upgrade pip
RUN pip install --no-cache-dir --timeout 300 --retries 3 -r requirements.txt

# Copy source code
COPY . .

# Expose health check port
EXPOSE 8010

# Run the supervisor (Bot + Scheduler)
CMD ["python", "supervisor.py"]
