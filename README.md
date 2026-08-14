# Relikt

Крамниця вінтажних годинників — лабораторна робота №4 (ВМПтФ): Django 5 + DRF + SimpleJWT + PostgreSQL у Docker Compose.

Репозиторій: https://github.com/LeoTkach/Relikt

Postgres у Compose лише внутрішній (`db:5432`, без publish на хост — щоб не конфліктувати з локальним Postgres).

Студент: **Ткач Л. Я.** - група **ПЗПІ-23-5** - рецензент **Саманцов О. О.**

## Запуск (основний спосіб)

Повсякденний старт **без зайвого rebuild** (рекомендовано):

```bash
cd ~/Relikt
chmod +x scripts/up.sh
./scripts/up.sh
```

Скрипт піднімає стек з уже зібраного `relikt-web:latest`. Rebuild робиться лише якщо образу немає або змінилися `Dockerfile` / `requirements.txt`.

Еквівалент вручну, коли образ уже є:

```bash
docker compose up -d
```

Повний rebuild (коли змінили залежності або Dockerfile):

```bash
docker compose build --pull=false web
docker compose up -d
```

`--pull=false` і `build.pull: false` у `docker-compose.yml` не тягнуть базовий образ з Docker Hub. База в Dockerfile — `alpine:latest` (має бути в локальному кеші).

### Якщо Docker Hub / DNS недоступні

Типова помилка:

```text
failed to resolve source metadata for docker.io/library/alpine:…
lookup registry-1.docker.io: no such host
```

Тоді:

1. Не запускайте `docker compose up --build` — він знову піде в registry.
2. Перевірте локальний кеш: `docker images | egrep 'relikt-web|alpine|postgres'`.
3. Підніміть уже зібране: `docker compose up -d` або `./scripts/up.sh`.
4. Rebuild offline можливий лише якщо базовий `alpine:latest` (або той тег, що в `FROM`) уже є локально: `docker compose build --pull=false web`.

Після старту:

| URL | Опис |
|-----|------|
| http://127.0.0.1:8000/ | Вітрина / каталог |
| http://127.0.0.1:8000/api/ | REST API (browsable) |
| http://127.0.0.1:8000/admin/ | Django admin |

Entrypoint чекає Postgres → `migrate` → `seed` → `collectstatic` → gunicorn. Якщо migrate падає, сервер не стартує.

### Демо-акаунти

| Логін | Пароль | Роль |
|-------|--------|------|
| `staff` | `relikt123` | staff / суперкористувач |
| `buyer` | `relikt123` | покупець |

### JWT

```bash
# реєстрація
curl -s -X POST http://127.0.0.1:8000/api/auth/register/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"demo","email":"demo@relikt.local","password":"relikt12345"}'

# логін
curl -s -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"buyer","password":"relikt123"}'
```

Далі: `Authorization: Bearer <access>`.

| Ресурс | Читання | Запис |
|--------|---------|--------|
| `/api/categories/`, `/api/products/` | всі | staff |
| `/api/orders/` | власник / staff | авторизовані |
| `/api/reviews/` | всі | авторизовані після покупки лота |

## Локально без Docker

Потрібен Postgres і змінні з `.env.example`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# виставте DATABASE_URL на локальний Postgres
python manage.py migrate
python manage.py seed
python manage.py runserver
```

## Тести

```bash
docker compose exec web python manage.py check
docker compose exec web python manage.py test
```

## Звіт

```bash
~/DataPulse/.venv-reports/bin/python docs/reports/lr04/build_lr4.py
```

DOCX/PDF і скріни локальні (gitignore).

## Структура

```
config/          # settings, urls, JWT
catalog/         # Category, Product + seed + UI views
orders/          # Order, OrderItem
reviews/         # Review
accounts/        # auth, кабінет, логи
templates/       # вітрина + dashboard
scripts/up.sh    # старт без зайвого rebuild
Dockerfile
docker-compose.yml
entrypoint.sh
```
