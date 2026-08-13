from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Category, Product
from orders.models import Order, OrderItem
from reviews.models import Review

User = get_user_model()


class Command(BaseCommand):
    help = "Seed Relikt demo data (categories, products, users, orders, reviews)"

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
            (
                "poljot-sturmanskie",
                categories["radyanski"],
                "Політ «Штурманские»",
                "Політ",
                1965,
                "Хронограф для авіації — символ радянської точності.",
                Decimal("18500.00"),
                2,
            ),
            (
                "raketa-kopernik",
                categories["radyanski"],
                "Ракета «Коперник»",
                "Ракета",
                1974,
                "Рідкісний циферблат із обертовим диском планет.",
                Decimal("9200.00"),
                1,
            ),
            (
                "omega-seamaster-60",
                categories["mehanika"],
                "Omega Seamaster",
                "Omega",
                1962,
                "Дайверська класика з автоматичним калібром.",
                Decimal("45000.00"),
                1,
            ),
            (
                "tissot-seastar",
                categories["kvarc"],
                "Tissot Seastar Quartz",
                "Tissot",
                1982,
                "Надійний кварц для щоденного носіння.",
                Decimal("4800.00"),
                4,
            ),
            (
                "zenith-pocket",
                categories["kyshenkovi"],
                "Zenith кишеньковий",
                "Zenith",
                1920,
                "Срібний корпус, емалевий циферблат.",
                Decimal("27800.00"),
                1,
            ),
            (
                "hamilton-khaki",
                categories["vijskovi"],
                "Hamilton Khaki Field",
                "Hamilton",
                1988,
                "Польовий стиль з читабельним циферблатом.",
                Decimal("11200.00"),
                3,
            ),
        ]

        products = {}
        for slug, cat, name, brand, year, desc, price, stock in products_spec:
            prod, _ = Product.objects.update_or_create(
                slug=slug,
                defaults={
                    "category": cat,
                    "name": name,
                    "brand": brand,
                    "year": year,
                    "description": desc,
                    "price": price,
                    "stock": stock,
                    "is_active": True,
                },
            )
            products[slug] = prod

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

        if not Order.objects.filter(user=buyer, note="demo-seed").exists():
            order = Order.objects.create(
                user=buyer,
                status=Order.Status.PENDING,
                note="demo-seed",
                total=Decimal("0"),
            )
            item_price = products["hamilton-khaki"].price
            OrderItem.objects.create(
                order=order,
                product=products["hamilton-khaki"],
                quantity=1,
                unit_price=item_price,
            )
            order.total = item_price
            order.save(update_fields=["total"])

        self.stdout.write(self.style.SUCCESS("Relikt seed OK"))
        self.stdout.write("  staff / relikt123 (staff)")
        self.stdout.write("  buyer / relikt123 (покупець)")
