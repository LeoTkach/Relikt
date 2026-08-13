from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import AuditEvent, UserProfile
from catalog.models import (
    AtelierService,
    Category,
    FAQItem,
    Product,
    SiteSettings,
    Testimonial,
    WishlistItem,
)
from orders.models import Order, OrderItem
from reviews.models import Review

User = get_user_model()


class Command(BaseCommand):
    help = "Seed Relikt demo data (categories, products, CMS, users, orders, reviews)"

    @transaction.atomic
    def handle(self, *args, **options):
        staff, staff_created = User.objects.get_or_create(
            username="staff",
            defaults={
                "email": "staff@relikt.local",
                "is_staff": True,
                "is_superuser": True,
                "first_name": "Олена",
                "last_name": "Куратор",
            },
        )
        if staff_created or not staff.has_usable_password():
            staff.set_password("relikt123")
            staff.is_staff = True
            staff.is_superuser = True
            staff.save()

        buyer, buyer_created = User.objects.get_or_create(
            username="buyer",
            defaults={
                "email": "buyer@relikt.local",
                "first_name": "Ігор",
                "last_name": "Колекціонер",
            },
        )
        if buyer_created or not buyer.has_usable_password():
            buyer.set_password("relikt123")
            buyer.save()

        UserProfile.objects.update_or_create(
            user=staff,
            defaults={
                "display_name": "Олена Куратор",
                "phone": "+380441112233",
                "city": "Київ",
                "role": UserProfile.Role.STAFF,
                "email_confirmed": True,
                "accent_color": "#8a6a2e",
            },
        )
        UserProfile.objects.update_or_create(
            user=buyer,
            defaults={
                "display_name": "Ігор Колекціонер",
                "phone": "+380671234567",
                "city": "Львів",
                "delivery_notes": "Нова Пошта, відділення 12",
                "role": UserProfile.Role.BUYER,
                "email_confirmed": True,
                "accent_color": "#3d2a1a",
            },
        )

        SiteSettings.objects.update_or_create(
            pk=1,
            defaults={
                "tagline": "Вінтажні годинники · Київське ательє",
                "hero_kicker": "Ательє з 2014",
                "hero_title": "Годинники з історією",
                "hero_lead": (
                    "Підбираємо, перевіряємо й обслуговуємо механіку та кварц — "
                    "від радянських калібрів до європейської класики."
                ),
                "hero_cta_primary": "До каталогу",
                "hero_cta_secondary": "Про ательє",
                "atelier_kicker": "Майстерня",
                "atelier_title": "Сервіс і кураторський відбір",
                "atelier_body": (
                    "Кожен лот проходить огляд механізму, перевірку герметичності "
                    "там, де це доречно, і чесний опис стану."
                ),
                "featured_title": "На вітрині",
                "featured_lead": "Лоти, які зараз варто подивитися першими.",
                "categories_title": "Категорії",
                "categories_lead": "Оберіть епоху або тип механізму.",
                "cta_title": "Потрібна консультація?",
                "cta_body": "Напишіть або завітайте — підкажемо калібр і стан.",
                "cta_primary": "Переглянути лоти",
                "cta_secondary": "Увійти",
                "footer_blurb": "Relikt — ательє вінтажних годинників у Києві.",
                "contact_email": "hello@relikt.local",
                "contact_phone": "+380 44 000 00 00",
                "contact_address": "вул. Рейтарська, Київ",
                "contact_hours": "Вт–Сб 11:00–19:00",
                "demo_note": "Демо: buyer / staff · пароль relikt123",
            },
        )

        services = [
            (0, "Діагностика калібру", "Огляд механізму, точність ходу, змащення."),
            (1, "Підбір ремінця", "Шкіра, Nato, вінтажні браслети під корпус."),
            (2, "Кураторський відбір", "Чесний опис стану й походження лота."),
        ]
        for order, title, desc in services:
            AtelierService.objects.update_or_create(
                title=title,
                defaults={
                    "description": desc,
                    "sort_order": order,
                    "is_active": True,
                },
            )

        testimonials = [
            (
                0,
                "Марія П.",
                "Київ",
                "Купила Штурманские — сервіс пояснив кожну подряпину. Довіряю.",
                5,
            ),
            (
                1,
                "Андрій К.",
                "Одеса",
                "Замовляв кишеньковий Zenith. Упаковка й документи на рівні.",
                5,
            ),
            (
                2,
                "Оксана Л.",
                "Львів",
                "Після сервісу Hamilton ходить рівно. Повернуся по кварц.",
                4,
            ),
        ]
        for order, name, role, text, rating in testimonials:
            Testimonial.objects.update_or_create(
                author_name=name,
                defaults={
                    "author_role": role,
                    "text": text,
                    "rating": rating,
                    "sort_order": order,
                    "is_active": True,
                },
            )

        faqs = [
            (
                0,
                "Чи є гарантія на механіку?",
                "Так — базова перевірка ходу й 30 днів на сервісні питання щодо проданого лота.",
            ),
            (
                1,
                "Як оформлюється доставка?",
                "Нова Пошта або самовивіз з ательє. Деталі вказуєте в профілі.",
            ),
            (
                2,
                "Чи можна залишити відгук без покупки?",
                "Ні — відгуки лише після підтвердженого замовлення цього лота.",
            ),
        ]
        for order, q, a in faqs:
            FAQItem.objects.update_or_create(
                question=q,
                defaults={"answer": a, "sort_order": order, "is_active": True},
            )

        categories_spec = [
            ("mehanika", "Механіка", "Класичні механічні калібри без батарейки."),
            ("kvarc", "Кварц", "Точні кварцові вінтажні моделі 1970–90-х."),
            ("kyshenkovi", "Кишенькові", "Кишенькові годинники й ланцюжки."),
            ("vijskovi", "Військові", "Польові й пілотські інструменти."),
            ("radyanski", "Радянські", "Політ, Ракета, Восток та інші."),
        ]
        categories = {}
        for slug, name, desc in categories_spec:
            cat, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "description": desc},
            )
            categories[slug] = cat

        products_spec = [
            {
                "slug": "poljot-sturmanskie",
                "category": categories["radyanski"],
                "name": "Політ «Штурманские»",
                "brand": "Політ",
                "year": 1965,
                "description": "Хронограф для авіації — символ радянської точності.",
                "movement": "3133 хронограф",
                "case_size_mm": 38,
                "reference": "3133-1",
                "condition": Product.Condition.GOOD,
                "price": Decimal("18500.00"),
                "stock": 2,
                "is_featured": True,
            },
            {
                "slug": "raketa-kopernik",
                "category": categories["radyanski"],
                "name": "Ракета «Коперник»",
                "brand": "Ракета",
                "year": 1974,
                "description": "Рідкісний циферблат із обертовим диском планет.",
                "movement": "2609.HA",
                "case_size_mm": 40,
                "reference": "Kopernik-74",
                "condition": Product.Condition.EXCELLENT,
                "price": Decimal("9200.00"),
                "stock": 1,
                "is_featured": True,
            },
            {
                "slug": "omega-seamaster-60",
                "category": categories["mehanika"],
                "name": "Omega Seamaster",
                "brand": "Omega",
                "year": 1962,
                "description": "Дайверська класика з автоматичним калібром.",
                "movement": "Cal. 552",
                "case_size_mm": 36,
                "reference": "165.002",
                "condition": Product.Condition.GOOD,
                "price": Decimal("45000.00"),
                "stock": 1,
                "is_featured": True,
            },
            {
                "slug": "tissot-seastar",
                "category": categories["kvarc"],
                "name": "Tissot Seastar Quartz",
                "brand": "Tissot",
                "year": 1982,
                "description": "Надійний кварц для щоденного носіння.",
                "movement": "ETA quartz",
                "case_size_mm": 35,
                "reference": "Seastar-Q82",
                "condition": Product.Condition.GOOD,
                "price": Decimal("4800.00"),
                "stock": 4,
                "is_featured": False,
            },
            {
                "slug": "zenith-pocket",
                "category": categories["kyshenkovi"],
                "name": "Zenith кишеньковий",
                "brand": "Zenith",
                "year": 1920,
                "description": "Срібний корпус, емалевий циферблат.",
                "movement": "Zenith pocket calibre",
                "case_size_mm": 48,
                "reference": "ZP-1920",
                "condition": Product.Condition.FAIR,
                "price": Decimal("27800.00"),
                "stock": 1,
                "is_featured": False,
            },
            {
                "slug": "hamilton-khaki",
                "category": categories["vijskovi"],
                "name": "Hamilton Khaki Field",
                "brand": "Hamilton",
                "year": 1988,
                "description": "Польовий стиль з читабельним циферблатом.",
                "movement": "quartz field",
                "case_size_mm": 38,
                "reference": "Khaki-88",
                "condition": Product.Condition.EXCELLENT,
                "price": Decimal("11200.00"),
                "stock": 3,
                "is_featured": False,
            },
            {
                "slug": "vostok-amphibia",
                "category": categories["radyanski"],
                "name": "Восток Амфібія",
                "brand": "Восток",
                "year": 1985,
                "description": "Легендарний дайвер із запасом водозахисту.",
                "movement": "2416Б",
                "case_size_mm": 39,
                "reference": "420xxx",
                "condition": Product.Condition.GOOD,
                "price": Decimal("6500.00"),
                "stock": 5,
                "is_featured": False,
            },
            {
                "slug": "seiko-5-sports",
                "category": categories["mehanika"],
                "name": "Seiko 5 Sports",
                "brand": "Seiko",
                "year": 1978,
                "description": "Автоматик для щоденного носіння, вінтажний циферблат.",
                "movement": "7S26-era predecessor",
                "case_size_mm": 37,
                "reference": "6119-8460",
                "condition": Product.Condition.GOOD,
                "price": Decimal("8900.00"),
                "stock": 2,
                "is_featured": False,
            },
        ]

        products = {}
        for spec in products_spec:
            slug = spec["slug"]
            defaults = {k: v for k, v in spec.items() if k != "slug"}
            defaults["is_active"] = True
            prod, _ = Product.objects.update_or_create(slug=slug, defaults=defaults)
            products[slug] = prod

        now = timezone.now()
        # Multi-month purchase history for buyer charts + review gating
        order_plan = [
            ("seed-poljot", products["poljot-sturmanskie"], 1, now - timedelta(days=140), Order.Status.SHIPPED),
            ("seed-tissot", products["tissot-seastar"], 1, now - timedelta(days=95), Order.Status.SHIPPED),
            ("seed-hamilton", products["hamilton-khaki"], 1, now - timedelta(days=55), Order.Status.PAID),
            ("seed-vostok", products["vostok-amphibia"], 1, now - timedelta(days=20), Order.Status.PENDING),
        ]
        for note, product, qty, created, status in order_plan:
            order = Order.objects.filter(user=buyer, note=note).first()
            if order is None:
                order = Order.objects.create(
                    user=buyer,
                    status=status,
                    note=note,
                    total=product.price * qty,
                )
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=qty,
                    unit_price=product.price,
                )
            else:
                order.status = status
                order.total = product.price * qty
                order.save(update_fields=["status", "total"])
            Order.objects.filter(pk=order.pk).update(created_at=created)

        # Reviews only for purchased products
        Review.objects.update_or_create(
            product=products["poljot-sturmanskie"],
            user=buyer,
            defaults={
                "rating": 5,
                "text": "Живий хронограф, сервіс у Relikt на рівні.",
            },
        )
        Review.objects.update_or_create(
            product=products["tissot-seastar"],
            user=buyer,
            defaults={
                "rating": 4,
                "text": "Добре ходить, корпус у відмінному стані.",
            },
        )
        # Ensure no review on unpurchased Omega (for purchase-gate demos)
        Review.objects.filter(
            product=products["omega-seamaster-60"], user=buyer
        ).delete()

        WishlistItem.objects.update_or_create(
            user=buyer,
            product=products["omega-seamaster-60"],
        )
        WishlistItem.objects.update_or_create(
            user=buyer,
            product=products["zenith-pocket"],
        )
        WishlistItem.objects.update_or_create(
            user=buyer,
            product=products["raketa-kopernik"],
        )

        if not AuditEvent.objects.filter(
            user=buyer, action=AuditEvent.Action.LOGIN, message="seed-login"
        ).exists():
            AuditEvent.objects.create(
                action=AuditEvent.Action.LOGIN,
                user=buyer,
                message="seed-login",
                object_type="user",
                object_id=str(buyer.pk),
            )

        self.stdout.write(self.style.SUCCESS("Relikt seed OK"))
        self.stdout.write("  staff / relikt123 (staff)")
        self.stdout.write("  buyer / relikt123 (покупець)")
