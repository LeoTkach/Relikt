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
        "Методичка ЛР №4 вимагає не «ще один список товарів», а магазин, у якого "
        "є памʼять: пʼять повʼязаних таблиць, ORM, живі запити й захист API. "
        "Замість абстрактного ShopApp зібрано Relikt - ательє вінтажних "
        "годинників. Покупець гортає лоти, як вітрину майстерні, а не таблицю "
        "SKU; відгук пише лише той, хто вже купив; staff бачить, хто й коли "
        "зайшов. Чотири рівні методички тут не чекбокси, а шари одного місця: "
        "схема тримає каталог, ORM не душиться N+1, JWT закриває запис, логи "
        "роблять крамницю прозорою. Стек - Django 5, DRF, SimpleJWT, Postgres "
        "у Docker Compose.",
    )

    section_gap(builder)
    h(builder, "2 Хід роботи")
    p(
        builder,
        "Код лежить у https://github.com/LeoTkach/Relikt (Django 5, DRF, "
        "SimpleJWT, PostgreSQL 15, Gunicorn, WhiteNoise). Нижче - так, як "
        "ними користуються: спочатку хто увійшов, потім вітрина, каталог, "
        "лот, кабінет і staff-логи; схема, ORM, індекси й права - після "
        "екранів, щоб не розривати історію. DOCX/PDF і скріни в git не "
        "потрапляють - лише локально.",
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
        "У Relikt два входи в одну крамницю. З браузера - сесія Django: "
        "/accounts/login/, /accounts/register/, скидання пароля (рис. 1, 2). "
        "Після реєстрації одразу відкривається кабінет; сигнал створює "
        "UserProfile (роль buyer або staff, імʼя, місто, телефон). Листи "
        "йдуть у консоль; у DEBUG на сторінці done зʼявляється лінк - "
        "щоб на захисті не чекати SMTP. З клієнта API - SimpleJWT: "
        "register/login/refresh/me, access 2 год, refresh 7 діб. HTML "
        "тримається сесії, REST - Bearer. Демо: buyer і staff, пароль "
        "relikt123.",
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
        "Перший екран - не список карток, а майстерня: hero з заголовком "
        "ательє, CTA і SVG-годинником без CDN. Бренд Relikt у шапці один "
        "раз; H1 не повторює назву. Текст вітрини, послуги, цитати й FAQ "
        "живуть у БД (SiteSettings, AtelierService, Testimonial, FAQItem), "
        "а цифри лотів і оцінок рахуються з каталогу, не з шаблону. Колір "
        "зібрано шарами: примітиви в tokens.css, семантика (--color-text, "
        "--color-accent), компоненти в relikt.css без сирих hex. Єдиний "
        ".container і ритм --space-section, щоб секції не «плавали» різною "
        "шириною (рис. 3-5).",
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
        "Каталог - полиця, яку можна звузити: пошук, категорія, ціна, "
        "сортування. Параметри живуть у URL, тож посилання можна надіслати. "
        "З JavaScript сітка оновлюється fetch + pushState; без нього - "
        "звичайний GET. На сторінці шість лотів, далі пагінація. Картки "
        "тримаються типографіки й метаданих, без зайвої смужки зліва "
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
        "Картка лота - паспорт механізму: бренд, рік, калібр, діаметр, "
        "референс, стан, залишок, ціна. Звідси ж замовлення (з перевіркою "
        "складу) і обране. Відгук - не коментар під вітриною: форма "
        "зʼявляється лише якщо в нескасованому замовленні є цей лот. "
        "Гість бачить запрошення увійти, покупець без чека - пояснення, "
        "покупець зі чеком - оцінку з позначкою перевіреної купівлі. "
        "Той самий барʼєр стоїть і в API (HasPurchasedProduct), тож JWT "
        "його не обходить. Форми відповідають і AJAX з CSRF, і звичайним "
        "POST (рис. 8-10).",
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
        "Кабінет зібрано як майстерню покупця, не як анкету. Зліва - "
        "розділи (Огляд, Замовлення, Обране, Відгуки, Профіль, Безпека; "
        "у staff ще Моніторинг). Анонім йде на вхід. Огляд показує, скільки "
        "вже куплено, скільки витрачено, що в обраному й яку середню оцінку "
        "людина ставить. Суми йдуть через фільтр uah - з пробілом-тисячним "
        "і без зайвих ,00, щоб «41 000 ₴» не вилазило з картки. Графіки "
        "витрат і категорій малює сервер SVG-ом, без CDN. Чужі замовлення "
        "з URL не відкриваються (рис. 11-13).",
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
        "Крамниця памʼятає не лише лоти. Кожен помітний HTTP-запит "
        "(без статики) осідає в RequestLog: шлях, статус, мілісекунди, "
        "хто, звідки. Окремо - AuditEvent: вхід, реєстрація, замовлення, "
        "відгук, обране, зміна профілю. Staff відкриває /account/logs/ "
        "як журнал зміни: фільтр за людиною й датою, пагінація, середній "
        "час відповіді. Buyer отримує 403, анонім - редірект. У admin "
        "логи лише для читання, у Docker - ті самі рядки в stdout "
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
        "У підсумку вийшла не схема з методички, а місце, яким можна "
        "пройтися. Relikt тримає вітрину вінтажних годинників у Postgres, "
        "віддає її через ORM і REST, пускає покупця за сесією або JWT і "
        "не дозволяє писати відгук «з вулиці». Кабінет показує власні "
        "покупки й витрати, staff бачить журнал запитів - крамниця не "
        "німа. Індекси й prefetch тримають стрічку живою; Docker Compose "
        "піднімає web і базу однією командою. Код: "
        "https://github.com/LeoTkach/Relikt.",
    )
    p(
        builder,
        "Окремо лишаються ЛР 1-3 (Django-блог, UrbanChronicle, Android). "
        "Далі логічний крок - оплата й доставка, якщо зʼявиться спільний "
        "серверний контур, а не ще один CRUD.",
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
