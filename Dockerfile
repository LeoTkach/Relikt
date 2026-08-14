# Pinned by digest, not by a floating tag: `alpine:latest` moved to Alpine 3.23.4
# on this machine, and a mutable tag can shift the `python3` apk to a different
# minor at any time. This digest is the Alpine 3.21.7 image (Python 3.12.13) and
# is present in the local Docker cache, so builds still work with the registry
# down — Compose passes pull=false and never contacts Docker Hub.
#
# Resolved digests on this machine (docker images alpine --digests):
#   alpine:3.21   sha256:48b0309ca019d89d40f670aa1bc06e426dc0931948452e8491e3d65087abc07d  (3.21.7)
#   alpine:latest sha256:5b10f432ef3da1b8d4c7eb6c487f2f5a8f096bc91145e68878dd4a5019afde11  (3.23.4)
FROM alpine:3.21@sha256:48b0309ca019d89d40f670aa1bc06e426dc0931948452e8491e3d65087abc07d

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apk add --no-cache \
    python3 \
    py3-pip \
    libpq \
    tzdata \
    gcc \
    musl-dev \
    python3-dev \
    libpq-dev \
    && ln -sf python3 /usr/bin/python

COPY requirements.txt .
RUN pip install --no-cache-dir --break-system-packages -r requirements.txt \
    && apk del gcc musl-dev python3-dev libpq-dev

COPY . .

RUN chmod +x /app/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
