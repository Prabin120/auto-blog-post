FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies (curl for healthchecks if needed, build-essential for some python libs)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast package management
RUN pip install uv

# Copy dependency files first for caching
COPY pyproject.toml ./

# Install dependencies using uv
# --system installs into the system python, avoiding venv complexity inside docker
RUN uv pip install --system -r pyproject.toml
# Ensure schedule and requests are installed (if not in pyproject.toml yet)
RUN uv pip install --system requests schedule crewai

# Copy source code
COPY . .

# Expose health check port
EXPOSE 8010

# Run the supervisor (Bot + Scheduler)
CMD ["python", "supervisor.py"]
