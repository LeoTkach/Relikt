# Relikt

Крамниця вінтажних годинників — лабораторна робота №4 (ВМПтФ): Django 5 + DRF + SimpleJWT + PostgreSQL у Docker Compose.

Postgres у Compose лише внутрішній (`db:5432`, без publish на хост — щоб не конфліктувати з локальним Postgres).

Студент: **Ткач Л. Я.** · група **ПЗПІ-23-5** · рецензент **Саманцов О. О.**

## Запуск (основний спосіб)

```bash
cd ~/Relikt
docker compose up --build
```

Після старту:

| URL | Опис |
|-----|------|
| http://localhost:8000/ | Каталог (UI) |
| http://localhost:8000/api/ | REST API (browsable) |
| http://localhost:8000/admin/ | Django admin |

Entrypoint чекає Postgres → `migrate` → `seed` → gunicorn.

### Демо-акаунти

| Логін | Пароль | Роль |
|-------|--------|------|
| `staff` | `relikt123` | staff / суперкористувач |
| `buyer` | `relikt123` | покупець |

### JWT

```bash
# реєстрація
curl -s -X POST http://localhost:8000/api/auth/register/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"demo","email":"demo@relikt.local","password":"relikt12345"}'

# логін
curl -s -X POST http://localhost:8000/api/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"buyer","password":"relikt123"}'
```

Далі: `Authorization: Bearer <access>`.

| Ресурс | Читання | Запис |
|--------|---------|--------|
| `/api/categories/`, `/api/products/` | всі | staff |
| `/api/orders/` | власник / staff | авторизовані |
| `/api/reviews/` | всі | авторизовані (свої) |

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
accounts/        # register / me
templates/       # мінімальний каталог
Dockerfile
docker-compose.yml
entrypoint.sh
```
