#!/bin/sh
set -e
echo "Ожидание PostgreSQL..."
until pg_isready -h "$POSTGRES_SERVER" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" >/dev/null 2>&1; do
  sleep 1
done
echo "Применение миграций Alembic..."
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
