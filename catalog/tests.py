"""Purchase-gated reviews, API parity, and catalog correctness."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from catalog.models import Category, Product, WishlistItem
from orders.models import Order, OrderItem
from reviews.models import Review

User = get_user_model()


class ShopFixturesMixin:
    @classmethod
    def setUpTestData(cls):
        cls.cat_mech = Category.objects.create(
            name="Механіка", slug="mehanika", description="mech"
        )
        cls.cat_quartz = Category.objects.create(
            name="Кварц", slug="kvarc", description="quartz"
        )
        cls.buyer = User.objects.create_user(
            username="buyer_t", password="relikt123", email="buyer_t@test.local"
        )
        cls.other = User.objects.create_user(
            username="other_t", password="relikt123", email="other_t@test.local"
        )
        cls.staff = User.objects.create_user(
            username="staff_t",
            password="relikt123",
            email="staff_t@test.local",
            is_staff=True,
        )
        cls.bought = Product.objects.create(
            category=cls.cat_mech,
            name="Omega Test",
            slug="omega-test",
            brand="Omega",
            year=1962,
            description="bought lot",
            price=Decimal("1000.00"),
            stock=5,
            is_active=True,
        )
        cls.unbought = Product.objects.create(
            category=cls.cat_quartz,
            name="Tissot Test",
            slug="tissot-test",
            brand="Tissot",
            year=1980,
            description="never bought",
            price=Decimal("500.00"),
            stock=3,
            is_active=True,
        )
        cls.extra = Product.objects.create(
            category=cls.cat_mech,
            name="Seiko Test",
            slug="seiko-test",
            brand="Seiko",
            year=1978,
            description="filter filler",
            price=Decimal("2500.00"),
            stock=2,
            is_active=True,
        )
        order = Order.objects.create(
            user=cls.buyer,
            status=Order.Status.PAID,
            note="test-purchase",
            total=cls.bought.price,
        )
        OrderItem.objects.create(
            order=order,
            product=cls.bought,
            quantity=1,
            unit_price=cls.bought.price,
        )
        cls.buyer_order = order


class ReviewGateTests(ShopFixturesMixin, TestCase):
    def test_anonymous_product_page_has_no_review_form(self):
        res = self.client.get(reverse("catalog-detail", args=[self.bought.slug]))
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, 'data-review-form')
        self.assertContains(res, "Увійдіть")

    def test_anonymous_review_post_rejected(self):
        url = reverse("catalog-review", args=[self.bought.slug])
        before = Review.objects.count()
        res = self.client.post(url, {"rating": 5, "text": "hack"})
        self.assertIn(res.status_code, (302, 401, 403))
        self.assertEqual(Review.objects.count(), before)

    def test_non_buyer_sees_note_not_form_and_post_forbidden(self):
        self.client.login(username="buyer_t", password="relikt123")
        res = self.client.get(reverse("catalog-detail", args=[self.unbought.slug]))
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, 'data-review-form')
        self.assertContains(res, "після покупки")

        url = reverse("catalog-review", args=[self.unbought.slug])
        res = self.client.post(
            url,
            {"rating": 4, "text": "nope"},
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(res.status_code, 403)
        self.assertFalse(
            Review.objects.filter(user=self.buyer, product=self.unbought).exists()
        )

    def test_buyer_can_create_one_review_then_edit_not_duplicate(self):
        self.client.login(username="buyer_t", password="relikt123")
        url = reverse("catalog-review", args=[self.bought.slug])

        res = self.client.post(url, {"rating": 5, "text": "Чудовий лот"})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(
            Review.objects.filter(user=self.buyer, product=self.bought).count(), 1
        )
        review = Review.objects.get(user=self.buyer, product=self.bought)
        self.assertEqual(review.rating, 5)

        res = self.client.post(url, {"rating": 4, "text": "Оновлено"})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(
            Review.objects.filter(user=self.buyer, product=self.bought).count(), 1
        )
        review.refresh_from_db()
        self.assertEqual(review.rating, 4)
        self.assertEqual(review.text, "Оновлено")

    def test_verified_badge_only_when_purchase_exists(self):
        Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="ok"
        )
        Review.objects.create(
            user=self.other, product=self.bought, rating=3, text="ghost"
        )
        res = self.client.get(reverse("catalog-detail", args=[self.bought.slug]))
        self.assertEqual(res.status_code, 200)
        html = res.content.decode()

        def chunk_for(username: str) -> str:
            start = html.find(f"<strong>{username}</strong>")
            self.assertGreater(start, -1, username)
            end = html.find("</li>", start)
            return html[start:end]

        buyer_chunk = chunk_for("buyer_t")
        other_chunk = chunk_for("other_t")
        self.assertIn("Перевірена купівля", buyer_chunk)
        self.assertNotIn("Перевірена купівля", other_chunk)

    def test_cannot_edit_or_delete_another_users_review_html(self):
        review = Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="mine"
        )
        self.client.login(username="other_t", password="relikt123")
        # Direct update through product review endpoint as other user:
        # other did not purchase → 403; review unchanged
        res = self.client.post(
            reverse("catalog-review", args=[self.bought.slug]),
            {"rating": 1, "text": "hijack"},
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(res.status_code, 403)
        review.refresh_from_db()
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.text, "mine")

        res = self.client.post(
            reverse("account-reviews"),
            {"review_id": review.pk, "action": "delete"},
        )
        self.assertEqual(res.status_code, 404)
        self.assertTrue(Review.objects.filter(pk=review.pk).exists())


class ReviewAPIGateTests(ShopFixturesMixin, TestCase):
    def setUp(self):
        self.api = APIClient()

    def _jwt(self, user):
        return str(RefreshToken.for_user(user).access_token)

    def test_api_create_requires_purchase_session(self):
        self.api.force_authenticate(user=self.buyer)
        res = self.api.post(
            "/api/reviews/",
            {"product": self.unbought.pk, "rating": 5, "text": "no"},
            format="json",
        )
        self.assertIn(res.status_code, (400, 403))
        self.assertFalse(
            Review.objects.filter(user=self.buyer, product=self.unbought).exists()
        )

    def test_api_create_requires_purchase_jwt(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {self._jwt(self.buyer)}")
        res = self.api.post(
            "/api/reviews/",
            {"product": self.unbought.pk, "rating": 5, "text": "jwt-no"},
            format="json",
        )
        self.assertIn(res.status_code, (400, 403))
        self.assertFalse(
            Review.objects.filter(user=self.buyer, product=self.unbought).exists()
        )

    def test_api_buyer_can_create_and_cannot_duplicate(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {self._jwt(self.buyer)}")
        res = self.api.post(
            "/api/reviews/",
            {"product": self.bought.pk, "rating": 5, "text": "jwt-yes"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.data.get("verified_purchase"))
        res2 = self.api.post(
            "/api/reviews/",
            {"product": self.bought.pk, "rating": 3, "text": "again"},
            format="json",
        )
        self.assertEqual(res2.status_code, 400)
        self.assertEqual(
            Review.objects.filter(user=self.buyer, product=self.bought).count(), 1
        )

    def test_api_cannot_patch_or_delete_foreign_review(self):
        review = Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="owned"
        )
        self.api.force_authenticate(user=self.other)
        # other has no purchase → object permission fails
        res = self.api.patch(
            f"/api/reviews/{review.pk}/",
            {"rating": 1, "text": "stolen"},
            format="json",
        )
        self.assertIn(res.status_code, (403, 404))
        review.refresh_from_db()
        self.assertEqual(review.text, "owned")

        res = self.api.delete(f"/api/reviews/{review.pk}/")
        self.assertIn(res.status_code, (403, 404))
        self.assertTrue(Review.objects.filter(pk=review.pk).exists())


class OrderStockWishlistTests(ShopFixturesMixin, TestCase):
    def test_order_rejects_quantity_above_stock(self):
        self.client.login(username="buyer_t", password="relikt123")
        stock_before = self.bought.stock
        res = self.client.post(
            reverse("catalog-order", args=[self.bought.slug]),
            {"quantity": stock_before + 3},
            HTTP_ACCEPT="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(res.status_code, 409)
        self.bought.refresh_from_db()
        self.assertEqual(self.bought.stock, stock_before)

    def test_order_respects_stock_decrement(self):
        self.client.login(username="buyer_t", password="relikt123")
        stock_before = self.unbought.stock
        res = self.client.post(
            reverse("catalog-order", args=[self.unbought.slug]),
            {"quantity": 2},
        )
        self.assertEqual(res.status_code, 302)
        self.unbought.refresh_from_db()
        self.assertEqual(self.unbought.stock, stock_before - 2)
        self.assertTrue(
            OrderItem.objects.filter(
                order__user=self.buyer, product=self.unbought, quantity=2
            ).exists()
        )

    def test_wishlist_requires_login_and_is_user_scoped(self):
        url = reverse("catalog-wishlist", args=[self.bought.slug])
        res = self.client.post(url)
        self.assertIn(res.status_code, (302, 401, 403))
        self.assertEqual(WishlistItem.objects.count(), 0)

        self.client.login(username="buyer_t", password="relikt123")
        res = self.client.post(url)
        self.assertEqual(res.status_code, 302)
        self.assertTrue(
            WishlistItem.objects.filter(user=self.buyer, product=self.bought).exists()
        )
        self.assertFalse(
            WishlistItem.objects.filter(user=self.other, product=self.bought).exists()
        )


class CatalogFilterTests(ShopFixturesMixin, TestCase):
    def test_combined_filters_sort_price_and_pagination(self):
        # Fill enough lots for pagination (page size 6)
        for i in range(8):
            Product.objects.create(
                category=self.cat_mech,
                name=f"Lot {i}",
                slug=f"lot-{i}",
                brand="Brand",
                price=Decimal(100 + i * 10),
                stock=1,
                is_active=True,
            )

        res = self.client.get(
            reverse("catalog-list"),
            {
                "q": "omega",
                "category": "mehanika",
                "sort": "price_asc",
                "price_min": "900",
                "price_max": "1500",
            },
        )
        self.assertEqual(res.status_code, 200)
        products = list(res.context["products"])
        self.assertEqual(len(products), 1)
        self.assertEqual(products[0].slug, "omega-test")
        self.assertEqual(res.context["result_count"], 1)

        res = self.client.get(
            reverse("catalog-list"),
            {"category": "mehanika", "sort": "price_desc", "page": "1"},
        )
        self.assertEqual(res.status_code, 200)
        page_products = list(res.context["products"])
        prices = [p.price for p in page_products]
        self.assertEqual(prices, sorted(prices, reverse=True))
        self.assertLessEqual(len(page_products), 6)
        self.assertGreater(res.context["result_count"], 6)


class AccountAccessAndStatsTests(ShopFixturesMixin, TestCase):
    def test_dashboard_sections_require_login(self):
        paths = [
            reverse("account-overview"),
            reverse("account-orders"),
            reverse("account-wishlist"),
            reverse("account-reviews"),
            reverse("account-profile"),
            reverse("account-security"),
            reverse("staff-logs"),
        ]
        for path in paths:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 302, path)
            self.assertIn("/accounts/login", res.url)

    def test_staff_logs_403_for_buyer_200_for_staff(self):
        self.client.login(username="buyer_t", password="relikt123")
        res = self.client.get(reverse("staff-logs"))
        self.assertEqual(res.status_code, 403)

        self.client.logout()
        self.client.login(username="staff_t", password="relikt123")
        res = self.client.get(reverse("staff-logs"))
        self.assertEqual(res.status_code, 200)

    def test_orders_are_user_scoped(self):
        other_order = Order.objects.create(
            user=self.other,
            status=Order.Status.PENDING,
            note="other-only",
            total=Decimal("50.00"),
        )
        OrderItem.objects.create(
            order=other_order,
            product=self.extra,
            quantity=1,
            unit_price=self.extra.price,
        )

        self.client.login(username="buyer_t", password="relikt123")
        res = self.client.get(reverse("account-orders"))
        self.assertEqual(res.status_code, 200)
        order_ids = {o.pk for o in res.context["orders"]}
        self.assertIn(self.buyer_order.pk, order_ids)
        self.assertNotIn(other_order.pk, order_ids)

        res = self.client.get(
            reverse("account-order-detail", args=[other_order.pk])
        )
        self.assertEqual(res.status_code, 404)

        res = self.client.get(
            reverse("account-order-detail", args=[self.buyer_order.pk])
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context["order"].pk, self.buyer_order.pk)

    def test_overview_stats_match_database(self):
        Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="stats"
        )
        WishlistItem.objects.create(user=self.buyer, product=self.unbought)
        WishlistItem.objects.create(user=self.buyer, product=self.extra)

        self.client.login(username="buyer_t", password="relikt123")
        res = self.client.get(reverse("account-overview"))
        self.assertEqual(res.status_code, 200)

        orders = Order.objects.filter(user=self.buyer).exclude(
            status=Order.Status.CANCELLED
        )
        expected_spent = sum((o.total for o in orders), Decimal("0"))
        self.assertEqual(res.context["order_count"], orders.count())
        self.assertEqual(res.context["total_spent"], expected_spent)
        self.assertEqual(
            res.context["wishlist_count"],
            WishlistItem.objects.filter(user=self.buyer).count(),
        )
        self.assertEqual(
            res.context["review_count"],
            Review.objects.filter(user=self.buyer).count(),
        )
        self.assertEqual(res.context["avg_rating"], 5.0)
        self.assertEqual(len(res.context["chart_spend"]), 6)
        chart_total = sum(row["total"] for row in res.context["chart_spend"])
        self.assertEqual(Decimal(str(chart_total)), expected_spent)
