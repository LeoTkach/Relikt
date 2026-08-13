#!/usr/bin/env python3
"""Звіт з лабораторної роботи №4 (інтернет-магазин Relikt)."""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPORTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPORTS))

from zvit import (  # noqa: E402
    ReviewerInfo,
    StudentInfo,
    TitlePageConfig,
    ZvitBuilder,
    convert_docx_to_pdf,
)

from vmptf_common import (  # noqa: E402
    add_figure_if_exists,
    add_vmptf_title_page,
    code,
    h,
    p,
    section_gap,
)

SCREENSHOTS = ROOT / "screenshots"
OUT_DOCX = ROOT / "ВМПтФ лб 4 Ткач Л.docx"
DOCS_COPY = Path.home() / "Documents" / "ВМПтФ"


def main() -> None:
    config = TitlePageConfig(
        report_kind="з лабораторної роботи №4",
        discipline="з дисципліни «Високорівневі мови програмування та фреймворки»",
        student=StudentInfo(group="ПЗПІ-23-5", name="Ткач Л. Я."),
        reviewer=ReviewerInfo(name="Саманцов О. О."),
        city_year="Харків 2026",
    )

    builder = ZvitBuilder()
    add_vmptf_title_page(builder, config)

    builder.start_body()
    builder.add_paragraph(
        "ІНТЕРНЕТ-МАГАЗИН RELIKT НА DJANGO + DRF + JWT",
        kind="center",
        page_break_before=True,
    )

    section_gap(builder)
    h(builder, "1 Мета роботи")
    p(
        builder,
        "Метою роботи є реалізація інтернет-магазину за методичкою лабораторної "
        "роботи №4: схема бази даних, ORM CRUD через REST API, оптимізація "
        "запитів, JWT-автентифікація та розгортання через Docker Compose з "
        "PostgreSQL. Обрано бренд Relikt — крамниця вінтажних годинників і "
        "дрібної механіки (категорії за епохами/типами, лоти, замовлення, відгуки).",
    )

    section_gap(builder)
    h(builder, "2 Хід роботи")
    p(
        builder,
        "Проєкт зібрано в репозиторії Relikt (Django 5, Django REST Framework, "
        "SimpleJWT, PostgreSQL 16, Gunicorn). Звіти DOCX/PDF і скріни в git "
        "не потрапляють — лише локально.",
    )
    p(builder, "Запуск (основний спосіб):")
    code(
        builder,
        """cd ~/Relikt
docker compose up --build
# каталог: http://localhost:8000/
# API:     http://localhost:8000/api/
# admin:   http://localhost:8000/admin/""",
    )

    section_gap(builder)
    h(builder, "2.1 Схема бази даних (рівень 1)")
    p(
        builder,
        "П’ять сутностей предметної області плюс проміжна таблиця OrderItem "
        "для зв’язку M2M «замовлення ↔ товари»: User (Django auth), Category, "
        "Product, Order, Review, OrderItem. Зовнішні ключі з PROTECT/CASCADE, "
        "обмеження CheckConstraint на ціну й кількість, UniqueConstraint на "
        "відгук (user+product) і позицію (order+product). Демо-дані вносить "
        "management-команда seed (staff/buyer, категорії, лоти, відгуки, "
        "демо-замовлення).",
    )
    code(
        builder,
        """User ||--o{ Order
User ||--o{ Review
Category ||--o{ Product
Order ||--o{ OrderItem
Product ||--o{ OrderItem
Product ||--o{ Review""",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris1_catalog.png",
        "Рис. 1 — Каталог Relikt (UI після seed)",
    )

    section_gap(builder)
    h(builder, "2.2 ORM CRUD і REST API (рівень 2)")
    p(
        builder,
        "Моделі реалізовано в apps catalog, orders, reviews. ViewSet-и DRF "
        "дають create/retrieve/update/partial_update/destroy для категорій, "
        "товарів, замовлень і відгуків. Ендпоінти: /api/categories/, "
        "/api/products/, /api/orders/, /api/reviews/. Створення замовлення "
        "приймає вкладений список items; unit_price і total рахуються на "
        "сервері з поточної ціни Product.",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris2_api.png",
        "Рис. 2 — Browsable API /api/",
    )

    section_gap(builder)
    h(builder, "2.3 Оптимізація запитів (рівень 3)")
    p(
        builder,
        "На моделях додано db_index і Meta.indexes (slug, brand, status, "
        "складні індекси category+is_active, user+status тощо). У "
        "ProductViewSet — select_related(\"category\") і "
        "prefetch_related(\"reviews\"); у OrderViewSet — select_related(\"user\") "
        "і prefetch_related(\"items__product\", \"items__product__category\"); "
        "у ReviewViewSet — select_related(\"user\", \"product\", "
        "\"product__category\"). UI каталогу використовує ті самі прийоми.",
    )

    section_gap(builder)
    h(builder, "2.4 JWT-автентифікація (рівень 4)")
    p(
        builder,
        "Підключено SimpleJWT: /api/auth/register/, /api/auth/login/, "
        "/api/auth/refresh/, /api/auth/me/. Категорії й товари: читання "
        "відкрите, зміна — лише is_staff (IsStaffOrReadOnly). Замовлення — "
        "лише для авторизованих; об’єкт бачить власник або staff. Відгуки: "
        "читання всім, створення/редагування — авторизований власник "
        "(або staff). Демо: staff/relikt123, buyer/relikt123.",
    )
    code(
        builder,
        """curl -X POST http://localhost:8000/api/auth/login/ \\
  -H 'Content-Type: application/json' \\
  -d '{"username":"buyer","password":"relikt123"}'
# Authorization: Bearer <access>""",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris3_jwt.png",
        "Рис. 3 — Отримання JWT (login)",
    )

    section_gap(builder)
    h(builder, "2.5 Docker Compose")
    p(
        builder,
        "Dockerfile на базі python:3.12-slim встановлює залежності з "
        "requirements.txt. docker-compose.yml піднімає сервіси db "
        "(Postgres 15, volume relikt_pg, host-порт 5433) і web (порт 8000). Entrypoint "
        "чекає готовності Postgres, виконує migrate, seed, collectstatic "
        "і стартує gunicorn. Це основний спосіб здачі й демонстрації.",
    )
    code(
        builder,
        """services:
  db:   postgres:15   # host 5433→5432
  web:  build: .  ports: "8000:8000"
# entrypoint: wait → migrate → seed → gunicorn""",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris4_docker_ps.png",
        "Рис. 4 — docker compose ps",
    )

    section_gap(builder)
    h(builder, "2.6 Мінімальний UI каталогу")
    p(
        builder,
        "Для скрінів додано Django-шаблони: головна сторінка зі списком "
        "лотів і сторінка деталі з відгуками. Стилі — темна «вінтажна» "
        "палітра без окремого React-storefront (поза скоупом).",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris5_detail.png",
        "Рис. 5 — Сторінка лота з відгуками",
    )

    section_gap(builder)
    h(builder, "3 Висновки")
    p(
        builder,
        "Реалізовано інтернет-магазин Relikt: схема з 5 сутностей + OrderItem, "
        "CRUD REST API, індекси й select_related/prefetch_related, JWT з "
        "ролями buyer/staff, демо-сід і Docker Compose (web + Postgres 15). "
        "Тема відповідає методичці ЛР №4; оплата й React-вітрина навмисно "
        "не входили до скоупу.",
    )

    path = builder.save(OUT_DOCX)
    print(f"Saved: {path}")

    try:
        pdf = convert_docx_to_pdf(path)
        print(f"Saved: {pdf}")
    except Exception as exc:  # noqa: BLE001
        print(f"PDF skipped: {exc}")
        pdf = None

    DOCS_COPY.mkdir(parents=True, exist_ok=True)
    for f in (OUT_DOCX, pdf):
        if f and Path(f).exists():
            dest = DOCS_COPY / Path(f).name
            shutil.copy2(f, dest)
            print(f"Copied: {dest}")


if __name__ == "__main__":
    main()
