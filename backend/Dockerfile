FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for PyMuPDF & C extensions
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY alembic/ ./alembic/
COPY pyproject.toml alembic.ini ./

EXPOSE 8000

CMD ["uvicorn", "ai_interview_platform.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "src"]
