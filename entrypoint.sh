#!/bin/sh
set -e

echo "Waiting for Postgres..."
python - <<'PY'
import os, time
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
        print(f"  attempt {i + 1}: {exc}")
        time.sleep(2)
else:
    raise SystemExit("Postgres not available")
PY

python manage.py migrate --noinput
python manage.py seed
python manage.py collectstatic --noinput 2>/dev/null || true

exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2
