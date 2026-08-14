"""Ordering: stock discipline, server-side pricing, and per-user isolation."""

from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from catalog.models import Product
from catalog.testdata import PASSWORD, ShopFixturesMixin, jwt_for, place_order
from orders.models import Order, OrderItem


class OrderStockTests(ShopFixturesMixin, TestCase):
    """Stock is the hard limit; a refused order must leave it untouched."""

    def test_order_above_stock_is_refused_with_409(self):
        self.login_buyer()
        stock_before = self.unbought.stock
        res = self.client.post(
            reverse("catalog-order", args=[self.unbought.slug]),
            {"quantity": stock_before + 1},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(res.status_code, 409)
        self.assertEqual(res.json()["stock"], stock_before)
        self.unbought.refresh_from_db()
        self.assertEqual(self.unbought.stock, stock_before)
        self.assertFalse(
            OrderItem.objects.filter(order__user=self.buyer, product=self.unbought).exists()
        )

    def test_order_at_exactly_stock_succeeds_and_zeroes_it(self):
        self.login_buyer()
        stock_before = self.unbought.stock
        res = self.client.post(
            reverse("catalog-order", args=[self.unbought.slug]),
            {"quantity": stock_before},
        )
        self.assertEqual(res.status_code, 302)
        self.unbought.refresh_from_db()
        self.assertEqual(self.unbought.stock, 0)

    def test_stock_decrements_by_exactly_the_quantity_ordered(self):
        self.login_buyer()
        stock_before = self.unbought.stock
        self.client.post(
            reverse("catalog-order", args=[self.unbought.slug]), {"quantity": 2}
        )
        self.unbought.refresh_from_db()
        self.assertEqual(self.unbought.stock, stock_before - 2)

    def test_second_order_cannot_oversell_the_remainder(self):
        self.login_buyer()
        url = reverse("catalog-order", args=[self.unbought.slug])
        self.client.post(url, {"quantity": 2})
        self.unbought.refresh_from_db()
        remaining = self.unbought.stock

        res = self.client.post(
            url, {"quantity": remaining + 1}, HTTP_X_REQUESTED_WITH="XMLHttpRequest"
        )
        self.assertEqual(res.status_code, 409)
        self.unbought.refresh_from_db()
        self.assertEqual(self.unbought.stock, remaining)

    def test_non_positive_quantity_is_refused(self):
        self.login_buyer()
        stock_before = self.unbought.stock
        for quantity in (0, -3):
            with self.subTest(quantity=quantity):
                res = self.client.post(
                    reverse("catalog-order", args=[self.unbought.slug]),
                    {"quantity": quantity},
                    HTTP_X_REQUESTED_WITH="XMLHttpRequest",
                )
                self.assertEqual(res.status_code, 400)
        self.unbought.refresh_from_db()
        self.assertEqual(self.unbought.stock, stock_before)

    def test_ordering_requires_login(self):
        res = self.client.post(
            reverse("catalog-order", args=[self.unbought.slug]), {"quantity": 1}
        )
        self.assertEqual(res.status_code, 302)
        self.assertIn("/accounts/login", res.url)
        self.assertFalse(Order.objects.filter(user__isnull=True).exists())
        self.unbought.refresh_from_db()
        self.assertEqual(self.unbought.stock, 3)

    def test_inactive_lot_cannot_be_ordered(self):
        hidden = Product.objects.create(
            category=self.cat_mech,
            name="Hidden",
            slug="hidden-lot",
            brand="Ghost",
            price=Decimal("10.00"),
            stock=5,
            is_active=False,
        )
        self.login_buyer()
        res = self.client.post(
            reverse("catalog-order", args=[hidden.slug]), {"quantity": 1}
        )
        self.assertEqual(res.status_code, 404)
        hidden.refresh_from_db()
        self.assertEqual(hidden.stock, 5)


class OrderTotalsTests(ShopFixturesMixin, TestCase):
    """Money is computed from the catalog, never from the request body."""

    def test_html_order_total_is_price_times_quantity(self):
        self.login_buyer()
        self.client.post(
            reverse("catalog-order", args=[self.unbought.slug]), {"quantity": 2}
        )
        order = Order.objects.filter(user=self.buyer).order_by("-created_at").first()
        self.assertEqual(order.total, self.unbought.price * 2)

    def test_line_total_matches_quantity_times_unit_price(self):
        item = self.buyer_order.items.get()
        self.assertEqual(item.line_total, item.unit_price * item.quantity)
        self.assertEqual(
            sum(i.line_total for i in self.buyer_order.items.all()),
            self.buyer_order.total,
        )

    def test_api_total_ignores_client_supplied_total(self):
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        res = api.post(
            "/api/orders/",
            {
                "status": Order.Status.PENDING,
                "total": "1.00",
                "items": [{"product": self.extra.pk, "quantity": 2}],
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        order = Order.objects.get(pk=res.data["id"])
        self.assertEqual(order.total, self.extra.price * 2)
        self.assertEqual(order.items.get().unit_price, self.extra.price)

    def test_api_order_is_attributed_to_the_caller_not_the_payload(self):
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        res = api.post(
            "/api/orders/",
            {
                "user": self.other.pk,
                "items": [{"product": self.extra.pk, "quantity": 1}],
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(Order.objects.get(pk=res.data["id"]).user, self.buyer)


class OrderApiIsolationTests(ShopFixturesMixin, TestCase):
    """One user's orders must be invisible and untouchable to another."""

    def setUp(self):
        self.api = APIClient()
        self.other_order = place_order(self.other, self.extra, note="other-only")

    def test_anonymous_cannot_list_orders(self):
        res = self.api.get("/api/orders/")
        self.assertIn(res.status_code, (401, 403))

    def test_list_returns_only_own_orders_under_jwt(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        res = self.api.get("/api/orders/")
        self.assertEqual(res.status_code, 200)
        ids = {row["id"] for row in res.data["results"]}
        self.assertEqual(ids, {self.buyer_order.pk})

    def test_list_returns_only_own_orders_under_session(self):
        self.assertTrue(self.api.login(username="buyer_t", password=PASSWORD))
        res = self.api.get("/api/orders/")
        self.assertEqual(res.status_code, 200)
        ids = {row["id"] for row in res.data["results"]}
        self.assertEqual(ids, {self.buyer_order.pk})

    def test_direct_hit_on_another_users_order_id_is_404(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        res = self.api.get(f"/api/orders/{self.other_order.pk}/")
        self.assertEqual(res.status_code, 404)

    def test_cannot_patch_or_delete_another_users_order(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        res = self.api.patch(
            f"/api/orders/{self.other_order.pk}/",
            {"status": Order.Status.CANCELLED},
            format="json",
        )
        self.assertEqual(res.status_code, 404)
        res = self.api.delete(f"/api/orders/{self.other_order.pk}/")
        self.assertEqual(res.status_code, 404)
        self.other_order.refresh_from_db()
        self.assertEqual(self.other_order.status, Order.Status.PAID)

    def test_owner_can_retrieve_own_order(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        res = self.api.get(f"/api/orders/{self.buyer_order.pk}/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["id"], self.buyer_order.pk)

    def test_staff_can_see_every_order(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.staff)}")
        res = self.api.get("/api/orders/")
        self.assertEqual(res.status_code, 200)
        ids = {row["id"] for row in res.data["results"]}
        self.assertIn(self.buyer_order.pk, ids)
        self.assertIn(self.other_order.pk, ids)
