#!/bin/bash
set -e

echo "Waiting for Postgres to be ready..."
until pg_isready -h db -p 5432 -U postgres > /dev/null 2>&1; do
  sleep 1
done

echo "Running Alembic migrations..."
cd /app
DATABASE_URL=postgresql://postgres:postgres@db:5432/project_m alembic upgrade head

echo "Database schema synced."
