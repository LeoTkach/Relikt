#!/bin/sh
# Everyday Relikt start: reuse the existing image unless Dockerfile / requirements changed.
set -e
cd "$(dirname "$0")/.."

need_rebuild=0
if ! docker image inspect relikt-web:latest >/dev/null 2>&1; then
  need_rebuild=1
  reason="relikt-web:latest missing"
else
  img_created=$(docker image inspect relikt-web:latest --format '{{.Created}}')
  # Compare mtimes of build inputs against image Created (best-effort).
  newest_src=$(stat -f '%m' Dockerfile requirements.txt 2>/dev/null | sort -n | tail -1)
  img_epoch=$(date -j -f '%Y-%m-%dT%H:%M:%S' "$(printf '%s' "$img_created" | cut -c1-19)" '+%s' 2>/dev/null || echo 0)
  if [ -n "$newest_src" ] && [ "$newest_src" -gt "$img_epoch" ]; then
    need_rebuild=1
    reason="Dockerfile or requirements.txt newer than image"
  fi
fi

if [ "$need_rebuild" -eq 1 ]; then
  echo "Building relikt-web ($reason). Base pull disabled for offline use."
  if ! docker compose build --pull=false web; then
    echo "FATAL: build failed (often Docker Hub DNS). If relikt-web:latest exists, run:" >&2
    echo "  docker compose up -d" >&2
    exit 1
  fi
else
  echo "Using cached relikt-web:latest (no rebuild)."
fi

docker compose up -d
echo "Relikt: http://127.0.0.1:8000/"
