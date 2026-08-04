FROM node:22.13-alpine AS frontend-builder
WORKDIR /build/frontend-react

COPY frontend-react/package*.json ./
RUN npm ci

COPY frontend-react/ ./
RUN npm run build


FROM python:3.13-slim AS app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends gosu && \
    rm -rf /var/lib/apt/lists/* && \
    useradd -m -u 10001 appuser

COPY pyproject.toml README.md ./
COPY app/ ./app/
COPY migrations/ ./migrations/
COPY alembic.ini ./alembic.ini
COPY print_agent/ ./print_agent/
COPY scripts/bootstrap_admin.py ./scripts/bootstrap_admin.py
COPY scripts/start_production.sh ./scripts/start_production.sh
COPY scripts/validate_predeploy.py ./scripts/validate_predeploy.py

RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir .

COPY --from=frontend-builder /build/frontend-react/dist ./frontend-react/dist

RUN mkdir -p /data/product-images && \
    chown -R appuser:appuser /app /data && \
    chmod -R u=rwX,go=rX /app /data

EXPOSE 8000
CMD ["sh", "./scripts/start_production.sh"]
