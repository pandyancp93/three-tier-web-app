FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Update Debian security packages
RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

# Create non-root application user
RUN groupadd --system app \
    && useradd --system --gid app --home-dir /app app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY tests ./tests

USER app

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s \
    --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health',timeout=3)" || exit 1

CMD ["gunicorn","--bind","0.0.0.0:5000","--workers","2","--threads","4","--timeout","30","app:app"]
