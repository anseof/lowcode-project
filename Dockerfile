# House Checklist: container image (Week 9).
# Two stages: the first installs the libraries, the second is the slim image that ships.

# ---- Stage 1: build ----
FROM python:3.11-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- Stage 2: runtime ----
FROM python:3.11-slim
RUN useradd --create-home --uid 1000 appuser \
 && mkdir /data \
 && chown appuser:appuser /data
WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY --chown=appuser:appuser . .
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DATABASE_PATH=/data/app.db \
    PHOTO_FOLDER=/data/photos
USER appuser
VOLUME ["/data"]
EXPOSE 5000
CMD ["sh", "-c", "python tools/migrate.py \"$DATABASE_PATH\" && exec gunicorn --bind 0.0.0.0:5000 --workers 2 app:app"]
