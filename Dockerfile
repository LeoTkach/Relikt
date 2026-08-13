# Use a tag present in the local Docker cache. alpine:3.21 is not always
# cached on this machine; alpine:latest is. Builds set pull=false in Compose
# so offline work does not need Docker Hub DNS.
FROM alpine:latest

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
