#!/bin/sh
set -e

echo "Waiting for Postgres..."
python - <<'PY'
import os, sys, time
import psycopg

dsn = os.environ.get("DATABASE_URL")
if not dsn:
    dsn = (
        f"dbname={os.environ.get('POSTGRES_DB', 'relikt')} "
        f"user={os.environ.get('POSTGRES_USER', 'relikt')} "
        f"password={os.environ.get('POSTGRES_PASSWORD', 'relikt')} "
        f"host={os.environ.get('POSTGRES_HOST', 'db')} "
        f"port={os.environ.get('POSTGRES_PORT', '5432')}"
    )

for i in range(60):
    try:
        with psycopg.connect(dsn, connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        print("Postgres is ready")
        break
    except Exception as exc:
        print(f"  attempt {i + 1}: {exc}", flush=True)
        time.sleep(2)
else:
    print("FATAL: Postgres not available after 60 attempts", file=sys.stderr)
    raise SystemExit(1)
PY

echo "Applying migrations..."
if ! python manage.py migrate --noinput; then
  echo "FATAL: migrate failed — refusing to start server" >&2
  exit 1
fi

echo "Seeding demo data..."
python manage.py seed

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Starting gunicorn..."
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2
