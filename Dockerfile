# Etap 1: frontend (Vite) → frontend/dist
FROM node:22-slim AS front
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Etap 2: Django + gunicorn (+ cron w kontenerze „cron”)
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
# cron — kontener „cron” w compose (wygasanie propozycji, przypomnienia, wypłaty, reset demo).
# Bez gcc/libpq-dev: psycopg[binary] ma własne libpq.
RUN apt-get update && apt-get install -y --no-install-recommends cron && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt ./
COPY vendor/ ./vendor/
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=front /app/frontend/dist ./frontend/dist
RUN SECRET_KEY=tylko-build DEBUG=False python manage.py collectstatic --noinput \
    && chmod +x cron_entrypoint.sh && useradd -u 1000 -m app && mkdir -p public/media && chown -R app public/media
USER app
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py check --deploy --fail-level ERROR && gunicorn config.wsgi -b 0.0.0.0:8000 -w 3 --timeout 60 --access-logfile -"]
