#!/bin/sh
# Starts the process selected by PROCESS_TYPE: api (default) or worker.

set -e

case "${PROCESS_TYPE:-api}" in
  api)
    # With several API replicas, run these two once per deployment instead.
    echo "Running database migrations..."
    alembic upgrade head
    echo "Seeding the database..."
    python -m app.seeders.seed
    echo "Starting FastAPI application..."
    exec fastapi run --host 0.0.0.0 --port "${PORT:-8000}"
    ;;
  worker)
    echo "Starting Celery worker..."
    exec celery -A app.queues.worker worker --loglevel=info -Q default,email
    ;;
  *)
    echo "Unknown PROCESS_TYPE: $PROCESS_TYPE" >&2
    exit 1
    ;;
esac
