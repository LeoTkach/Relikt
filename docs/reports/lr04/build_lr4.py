#!/usr/bin/env python3
"""Звіт з лабораторної роботи №4 (інтернет-магазин Relikt)."""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPORTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPORTS))

# Локальний пакет zvit (спільний для звітів ВМПтФ).
ZVIT = Path.home() / "zvit"
if ZVIT.exists():
    sys.path.insert(0, str(ZVIT))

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
        "роботи №4 на чотирьох рівнях: схема бази даних, ORM CRUD через REST API, "
        "оптимізація запитів, JWT-автентифікація з розмежуванням прав. Обрано "
        "бренд Relikt - ательє вінтажних годинників: каталог лотів, замовлення, "
        "відгуки лише після покупки, кабінет покупця з аналітикою та staff-моніторинг "
        "запитів і аудит-подій. Розгортання - Docker Compose з PostgreSQL.",
    )

    section_gap(builder)
    h(builder, "2 Хід роботи")
    p(
        builder,
        "Проєкт зібрано в репозиторії Relikt (Django 5, Django REST Framework, "
        "SimpleJWT, PostgreSQL 15, Gunicorn, WhiteNoise). Нижче - у порядку "
        "користування: вхід, вітрина, каталог, лот, кабінет, staff-логи, Docker; "
        "далі технічні рівні методички (схема БД, ORM/API, оптимізація, права). "
        "Звіти DOCX/PDF і скріни в git не потрапляють - лише локально.",
    )
    p(builder, "Запуск:")
    code(
        builder,
        """cd ~/Relikt
docker compose up --build
# вітрина:  http://127.0.0.1:8000/
# API:      http://127.0.0.1:8000/api/
# admin:    http://127.0.0.1:8000/admin/
# демо:     buyer / relikt123, staff / relikt123""",
    )

    section_gap(builder)
    h(builder, "2.1 Автентифікація: сесія та JWT")
    p(
        builder,
        "Сесійні екрани Django: /accounts/login/, /accounts/register/, "
        "/accounts/password-reset/ (рис. 1, 2). Після реєстрації користувач "
        "одразу входить у сесію; сигнал створює UserProfile (роль buyer/"
        "staff, відображуване імʼя, місто, телефон). Скидання пароля йде "
        "через console EmailBackend; у DEBUG на сторінці done показується "
        "лінк підтвердження для лабораторної перевірки. Паралельно API "
        "SimpleJWT: /api/auth/register/, /api/auth/login/, refresh, me "
        "(access 2 год, refresh 7 діб). HTML-кабінет працює з сесією; "
        "REST - з Bearer-токеном.",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris1_login.png",
        "Рис. 1 - Форма входу з демо-акаунтом buyer",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris2_register.png",
        "Рис. 2 - Створення нового акаунта",
    )

    section_gap(builder)
    h(builder, "2.2 Вітрина й дизайн-система")
    p(
        builder,
        "Лендінг читає контент із БД (singleton SiteSettings, послуги "
        "AtelierService, відгуки Testimonial, FAQItem) і агрегати з каталогу "
        "(кількість лотів, категорій, замовлень, середня оцінка). У шапці бренд "
        "Relikt зʼявляється один раз; H1 - заголовок ательє з налаштувань. "
        "Візуально - темне дерево / латунь / чорнило: шари токенів у "
        "static/css/tokens.css (примітиви → семантика → компоненти в "
        "relikt.css). Компонентні правила не посилаються на сирі hex і "
        "не на primitive-рампи. Єдиний .container з --content-max і "
        "--gutter, вертикальний ритм --space-section / --space-block. "
        "Hero - офлайн SVG-годинник (partials/watch.html) з легким tilt, "
        "без CDN (рис. 3-5).",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris3_landing.png",
        "Рис. 3 - Hero лендінгу: заголовок ательє, CTA й SVG-годинник",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris3b_landing_mid.png",
        "Рис. 4 - Картки агрегатів (8 лотів, 5 категорій, сер. оцінка 4,5) і блок «На вітрині»",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris3c_landing_lower.png",
        "Рис. 5 - FAQ: відгук лише після підтвердженого замовлення, CTA консультації",
    )

    section_gap(builder)
    h(builder, "2.3 Каталог")
    p(
        builder,
        "Сторінка /catalog/ приймає query-параметри q, category, sort, "
        "price_min, price_max, page. Результати пагінуються по 6 лотів; "
        "стан фільтрів тримається в URL. static/js/relikt.js оновлює сітку "
        "через fetch + pushState для будь-якого відвідувача з JavaScript; "
        "без JS форма й посилання пагінації працюють звичайним GET. "
        "Картки лотів - типографіка й метадані, без лівого accent-stripe "
        "(рис. 6, 7).",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris4_catalog_filters.png",
        "Рис. 6 - Фільтр каталогу: q=omega, категорія «Механіка», ціна 1000-50000, 1 лот",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris4b_catalog_grid.png",
        "Рис. 7 - Повна сітка без фільтра: 8 лотів, шість карток на першій сторінці",
    )

    section_gap(builder)
    h(builder, "2.4 Лот, замовлення й відгуки")
    p(
        builder,
        "Деталь лота показує бренд, рік, механізм, діаметр, референс, стан, "
        "залишок і ціну. Авторизований покупець оформлює замовлення з "
        "кількістю (перевірка stock) або додає лот в WishlistItem. Відгук "
        "доступний лише якщо є OrderItem цього продукту в нескасованому "
        "замовленні користувача (user_has_purchased); інакше - пояснення. "
        "У списку відгуків - позначка перевіреної покупки. Той самий rule "
        "діє в DRF ReviewSerializer / HasPurchasedProduct. Форми замовлення, "
        "обраного й відгуку відповідають JSON при AJAX (X-CSRFToken) і "
        "звичайним POST без JavaScript (рис. 8-10).",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris5_product_reviews.png",
        "Рис. 8 - Політ «Штурманские»: специфікація, залишок 2, форма замовлення й обране",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris5b_product_mid.png",
        "Рис. 9 - Відгук buyer з позначкою перевіреної покупки та форма оновлення оцінки",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris5c_product_lower.png",
        "Рис. 10 - Схожі лоти під відгуком: Восток Амфібія й Ракета «Коперник»",
    )

    section_gap(builder)
    h(builder, "2.5 Кабінет покупця")
    p(
        builder,
        "Зона /account/* захищена login_required: анонім отримує редірект "
        "на вхід. Навігація: Огляд, Замовлення, Обране, Відгуки, Профіль, "
        "Безпека; для is_staff додається Моніторинг. Огляд зводить кількість "
        "замовлень, суму витрат, обране, відгуки, середню оцінку; гроші "
        "форматуються фільтром uah (нерозривний пробіл, без зайвих ,00) "
        "й окремим символом ₴, щоб довгі суми лишалися в один рядок. "
        "SVG-графік витрат за місяцями й бари за категоріями будуються на "
        "сервері без зовнішніх CDN. Розділ «Замовлення» і order detail "
        "показують лише власні записи користувача (рис. 11-13).",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris6_dashboard_overview.png",
        "Рис. 11 - Огляд кабінету: 4 замовлення, 41 000 ₴, SVG-графіки витрат і категорій",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris6b_dashboard_charts.png",
        "Рис. 12 - Останнє замовлення №4 (очікує, 6 500 ₴) і стрічка audit-подій buyer",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris7_dashboard_orders.png",
        "Рис. 13 - Історія замовлень зі статусами очікує / оплачено / відправлено",
    )

    section_gap(builder)
    h(builder, "2.6 Staff-моніторинг і аудит")
    p(
        builder,
        "Middleware RequestLogMiddleware пише шлях, метод, статус, "
        "тривалість, IP і user-agent у RequestLog. Бізнес-події "
        "(login/logout/register, замовлення, відгук, wishlist, профіль) "
        "йдуть у AuditEvent через accounts.audit.log_audit. Сторінка "
        "/account/logs/ доступна лише staff (анонім - редірект, "
        "звичайний buyer - 403): фільтри за користувачем, статусом і "
        "датами, пагінація request/audit-журналів, summary volume/avg ms. "
        "У Django admin логи - read-only. Структуровані рядки "
        "django.request / accounts.request / accounts.audit йдуть у stdout "
        "(рис. 14-16).",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris8_staff_logs.png",
        "Рис. 14 - Staff-моніторинг: картки volume/avg ms і фільтри за користувачем, статусом, датами",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris8b_staff_logs_mid.png",
        "Рис. 15 - HTTP-журнал GET/POST зі статусами 200/302 і колонка audit-подій",
    )
    add_figure_if_exists(
        builder,
        SCREENSHOTS / "ris8c_staff_logs_lower.png",
        "Рис. 16 - Пагінація HTTP-журналу (сторінка 1/6) і нижні рядки login/logout в аудиті",
    )

    section_gap(builder)
    h(builder, "2.7 Схема бази даних (рівень 1)")
    p(
        builder,
        "Доменні сутності: Category, Product (механізм, розмір корпусу, "
        "референс, стан, фото, is_featured), WishlistItem, Order, "
        "OrderItem, Review; контент лендінгу - SiteSettings, "
        "AtelierService, Testimonial, FAQItem; акаунт і спостереження - "
        "UserProfile, RequestLog, AuditEvent. Звʼязки: Category 1-N "
        "Product; User 1-N Order / Review / WishlistItem; Order 1-N "
        "OrderItem N-1 Product; User 1-1 UserProfile. Обмеження: "
        "CheckConstraint на ціну й кількість, UniqueConstraint на відгук "
        "(user+product) і wishlist (user+product), PROTECT на категорію "
        "й товар у позиції замовлення. Демо наповнює management-команда "
        "seed (buyer, staff, лоти, замовлення, відгуки).",
    )
    code(
        builder,
        """User ||--|| UserProfile
User ||--o{ Order ||--o{ OrderItem }o--|| Product
User ||--o{ Review }o--|| Product
User ||--o{ WishlistItem }o--|| Product
Category ||--o{ Product
SiteSettings (singleton) | AtelierService | Testimonial | FAQItem
User ||--o{ RequestLog
User ||--o{ AuditEvent""",
    )

    section_gap(builder)
    h(builder, "2.8 ORM CRUD і REST API (рівень 2)")
    p(
        builder,
        "Apps catalog, orders, reviews, accounts. DRF ViewSet-и на "
        "/api/categories/, /api/products/, /api/orders/, /api/reviews/ "
        "дають повний CRUD. Створення замовлення приймає вкладені items; "
        "unit_price і total рахуються на сервері з поточної ціни Product. "
        "Паралельно HTML-views виконують ті самі операції формами "
        "(order, review, wishlist) з JSON-відповіддю для AJAX.",
    )
    code(
        builder,
        """curl -X POST http://127.0.0.1:8000/api/auth/login/ \\
  -H 'Content-Type: application/json' \\
  -d '{"username":"buyer","password":"relikt123"}'
# Authorization: Bearer <access>""",
    )

    section_gap(builder)
    h(builder, "2.9 Оптимізація запитів (рівень 3)")
    p(
        builder,
        "Індекси на slug/name категорії; category+is_active, price, slug, "
        "is_featured+is_active продукту; user+status і created_at "
        "замовлення; product+created_at і rating відгуку; складені індекси "
        "RequestLog/AuditEvent. У вибірках: ProductViewSet і UI - "
        "select_related(\"category\") + prefetch_related(\"reviews\"); "
        "OrderViewSet - select_related(\"user\") + "
        "prefetch_related(\"items__product\"); ReviewViewSet - "
        "select_related(\"user\", \"product\", \"product__category\"); "
        "кабінет і staff-логи - select_related на user/product.",
    )

    section_gap(builder)
    h(builder, "2.10 Безпека та розмежування прав (рівень 4)")
    p(
        builder,
        "Категорії/товари: читання відкрите, зміна - IsStaffOrReadOnly. "
        "Замовлення - лише авторизований власник (або staff); queryset "
        "API відсікає чужі записи. Відгуки: читання всім; create/update - "
        "лише після покупки лота, чужий відгук не редагується. Кабінет - "
        "login_required; /account/logs/ - лише is_staff (403 для buyer). "
        "CSRF на формах; AJAX надсилає X-CSRFToken. JWT описано в §2.1 - "
        "тут лишається розмежування прав, а не повтор механіки токенів.",
    )

    section_gap(builder)
    h(builder, "2.11 Docker Compose й entrypoint")
    p(
        builder,
        "Сервіси: db (postgres:15, volume relikt_pg, порт лише всередині "
        "мережі compose, healthcheck pg_isready) і web (build ., publish "
        "8000, pull_policy: missing). Базовий Alpine у Dockerfile "
        "зафіксовано digest-ом 3.21, щоб офлайн-збірка не залежала від "
        "плаваючого alpine:latest. Entrypoint чекає Postgres, виконує "
        "migrate (при помилці - exit 1, сервер не стартує), seed, "
        "collectstatic, потім gunicorn. Моделі й міграції завжди йдуть "
        "одним комітом, щоб схема не відставала від коду.",
    )
    code(
        builder,
        """services:
  db:  postgres:15   # internal DNS: db
  web: build: .  ports: "8000:8000"
# entrypoint: wait → migrate → seed → collectstatic → gunicorn""",
    )

    section_gap(builder)
    h(builder, "3 Висновки")
    p(
        builder,
        "Реалізовано інтернет-магазин Relikt: сесія й JWT, CMS-лендінг і "
        "каталог з фільтрами, лоти з purchase-gated відгуками, кабінет зі "
        "статистикою й графіками, staff-моніторинг RequestLog/AuditEvent, "
        "індекси й select_related/prefetch_related, Docker Compose "
        "(web + Postgres 15). Дизайн - шари CSS-токенів і єдиний "
        "container; AJAX підсилює UX без блокування звичайних форм. Тема "
        "відповідає методичці ЛР №4.",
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
