"""Shared shop fixtures.

Lives outside ``tests.py`` on purpose: every app's test module imports from here,
and a plain module keeps the test runner from discovering the same ``TestCase``
twice.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken

from catalog.models import Category, Product
from orders.models import Order, OrderItem

User = get_user_model()

PASSWORD = "relikt123"


def make_users():
    """A purchaser, a second purchaser of the same lot, a bystander, and staff."""
    buyer = User.objects.create_user(
        username="buyer_t", password=PASSWORD, email="buyer_t@test.local"
    )
    other = User.objects.create_user(
        username="other_t", password=PASSWORD, email="other_t@test.local"
    )
    co_buyer = User.objects.create_user(
        username="cobuyer_t", password=PASSWORD, email="cobuyer_t@test.local"
    )
    staff = User.objects.create_user(
        username="staff_t",
        password=PASSWORD,
        email="staff_t@test.local",
        is_staff=True,
    )
    return buyer, other, co_buyer, staff


def make_catalog():
    cat_mech = Category.objects.create(
        name="Механіка", slug="mehanika", description="mech"
    )
    cat_quartz = Category.objects.create(
        name="Кварц", slug="kvarc", description="quartz"
    )
    bought = Product.objects.create(
        category=cat_mech,
        name="Omega Test",
        slug="omega-test",
        brand="Omega",
        year=1962,
        description="bought lot",
        price=Decimal("1000.00"),
        stock=5,
        is_active=True,
    )
    unbought = Product.objects.create(
        category=cat_quartz,
        name="Tissot Test",
        slug="tissot-test",
        brand="Tissot",
        year=1980,
        description="never bought",
        price=Decimal("500.00"),
        stock=3,
        is_active=True,
    )
    extra = Product.objects.create(
        category=cat_mech,
        name="Seiko Test",
        slug="seiko-test",
        brand="Seiko",
        year=1978,
        description="filter filler",
        price=Decimal("2500.00"),
        stock=2,
        is_active=True,
    )
    return cat_mech, cat_quartz, bought, unbought, extra


def place_order(user, product, quantity=1, status=Order.Status.PAID, note="test-purchase"):
    """Create a paid order for ``product`` so purchase-gated features unlock."""
    order = Order.objects.create(
        user=user,
        status=status,
        note=note,
        total=product.price * quantity,
    )
    OrderItem.objects.create(
        order=order,
        product=product,
        quantity=quantity,
        unit_price=product.price,
    )
    return order


def jwt_for(user) -> str:
    """Bearer value for SimpleJWT-authenticated API calls."""
    return str(RefreshToken.for_user(user).access_token)


class ShopFixturesMixin:
    """Catalog + users + one paid order for ``buyer`` on ``bought``."""

    @classmethod
    def setUpTestData(cls):
        cls.buyer, cls.other, cls.co_buyer, cls.staff = make_users()
        (
            cls.cat_mech,
            cls.cat_quartz,
            cls.bought,
            cls.unbought,
            cls.extra,
        ) = make_catalog()
        cls.buyer_order = place_order(cls.buyer, cls.bought)
        # A second genuine purchaser of the same lot: proves that "has purchased"
        # alone must not grant edit rights over somebody else's review.
        cls.co_buyer_order = place_order(cls.co_buyer, cls.bought)

    def login_buyer(self):
        self.assertTrue(self.client.login(username="buyer_t", password=PASSWORD))

    def login_as(self, username):
        self.assertTrue(self.client.login(username=username, password=PASSWORD))
