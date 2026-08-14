"""The purchase-before-review rule, proven on the DRF surface.

The HTML surface is covered in ``catalog.tests``; here the focus is the API:
session auth and JWT must reach the same verdict, denials must be a real 401/403
rather than a crash, and "has purchased" must never be mistaken for ownership.
"""

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from catalog.testdata import PASSWORD, ShopFixturesMixin, jwt_for, place_order
from orders.models import Order
from reviews.models import Review


class ReviewApiAuthTests(ShopFixturesMixin, TestCase):
    """Anonymous callers are refused, and refused cleanly."""

    def setUp(self):
        self.api = APIClient()

    def test_anonymous_create_is_rejected_not_crashed(self):
        res = self.api.post(
            "/api/reviews/",
            {"product": self.bought.pk, "rating": 5, "text": "anon"},
            format="json",
        )
        self.assertIn(res.status_code, (401, 403))
        self.assertLess(res.status_code, 500)
        self.assertEqual(Review.objects.count(), 0)

    def test_garbage_bearer_token_is_rejected_not_crashed(self):
        self.api.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")
        res = self.api.post(
            "/api/reviews/",
            {"product": self.bought.pk, "rating": 5, "text": "forged"},
            format="json",
        )
        self.assertEqual(res.status_code, 401)
        self.assertEqual(Review.objects.count(), 0)

    def test_missing_product_is_a_validation_error_not_a_crash(self):
        """A malformed body must not reach the ORM as a bad lookup."""
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        for payload in (
            {"rating": 5, "text": "no product"},
            {"product": "not-an-int", "rating": 5, "text": "bad pk"},
            {"product": 99999, "rating": 5, "text": "missing pk"},
        ):
            with self.subTest(payload=payload):
                res = self.api.post("/api/reviews/", payload, format="json")
                self.assertLess(res.status_code, 500)
                self.assertIn(res.status_code, (400, 403))
        self.assertEqual(Review.objects.count(), 0)

    def test_review_list_is_public_and_filterable_by_product(self):
        Review.objects.create(user=self.buyer, product=self.bought, rating=5, text="a")
        Review.objects.create(user=self.co_buyer, product=self.bought, rating=4, text="b")
        res = self.api.get("/api/reviews/", {"product": self.bought.slug})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["results"]), 2)

        res = self.api.get("/api/reviews/", {"product": self.unbought.slug})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["results"]), 0)


class ReviewApiPurchaseGateTests(ShopFixturesMixin, TestCase):
    """Only a real, non-cancelled purchase unlocks writing a review."""

    def setUp(self):
        self.api = APIClient()

    def _post_review(self, product, text):
        return self.api.post(
            "/api/reviews/",
            {"product": product.pk, "rating": 5, "text": text},
            format="json",
        )

    def test_non_purchaser_denied_under_session_auth(self):
        self.assertTrue(self.api.login(username="buyer_t", password=PASSWORD))
        res = self._post_review(self.unbought, "session-no")
        self.assertEqual(res.status_code, 403)
        self.assertFalse(
            Review.objects.filter(user=self.buyer, product=self.unbought).exists()
        )

    def test_non_purchaser_denied_under_jwt_auth(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        res = self._post_review(self.unbought, "jwt-no")
        self.assertEqual(res.status_code, 403)
        self.assertFalse(
            Review.objects.filter(user=self.buyer, product=self.unbought).exists()
        )

    def test_session_and_jwt_agree_for_a_purchaser(self):
        """Same user, same lot, two auth schemes, same verdict."""
        self.assertTrue(self.api.login(username="buyer_t", password=PASSWORD))
        session_res = self._post_review(self.bought, "session-yes")
        self.assertEqual(session_res.status_code, 201)
        Review.objects.filter(user=self.buyer, product=self.bought).delete()

        self.api.logout()
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        jwt_res = self._post_review(self.bought, "jwt-yes")
        self.assertEqual(jwt_res.status_code, 201)

    def test_cancelled_order_does_not_unlock_reviews(self):
        place_order(self.other, self.unbought, status=Order.Status.CANCELLED)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.other)}")
        res = self._post_review(self.unbought, "cancelled")
        self.assertEqual(res.status_code, 403)
        self.assertFalse(
            Review.objects.filter(user=self.other, product=self.unbought).exists()
        )

    def test_pending_order_does_unlock_reviews(self):
        """Only cancellation revokes the right — pending/shipped still count."""
        place_order(self.other, self.unbought, status=Order.Status.PENDING)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.other)}")
        res = self._post_review(self.unbought, "pending")
        self.assertEqual(res.status_code, 201)

    def test_purchaser_creates_exactly_one_review_per_lot(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        first = self._post_review(self.bought, "first")
        self.assertEqual(first.status_code, 201)

        second = self._post_review(self.bought, "second")
        self.assertEqual(second.status_code, 400)
        self.assertEqual(
            Review.objects.filter(user=self.buyer, product=self.bought).count(), 1
        )
        self.assertEqual(
            Review.objects.get(user=self.buyer, product=self.bought).text, "first"
        )


class ReviewApiOwnershipTests(ShopFixturesMixin, TestCase):
    """Editing and deleting are owner-only, purchase or no purchase."""

    def setUp(self):
        self.api = APIClient()
        self.review = Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="mine"
        )

    def test_owner_can_edit_own_review(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        res = self.api.patch(
            f"/api/reviews/{self.review.pk}/", {"rating": 3, "text": "edited"}, format="json"
        )
        self.assertEqual(res.status_code, 200)
        self.review.refresh_from_db()
        self.assertEqual(self.review.rating, 3)
        self.assertEqual(self.review.text, "edited")

    def test_owner_can_delete_own_review(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}")
        res = self.api.delete(f"/api/reviews/{self.review.pk}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(Review.objects.filter(pk=self.review.pk).exists())

    def test_co_purchaser_of_same_lot_cannot_edit_someone_elses_review(self):
        """The sharpest case: co_buyer owns a real order for this exact lot."""
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.co_buyer)}")
        res = self.api.patch(
            f"/api/reviews/{self.review.pk}/", {"rating": 1, "text": "hijack"}, format="json"
        )
        self.assertEqual(res.status_code, 403)
        self.review.refresh_from_db()
        self.assertEqual(self.review.text, "mine")

    def test_co_purchaser_cannot_delete_someone_elses_review(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.co_buyer)}")
        res = self.api.delete(f"/api/reviews/{self.review.pk}/")
        self.assertEqual(res.status_code, 403)
        self.assertTrue(Review.objects.filter(pk=self.review.pk).exists())

    def test_stranger_cannot_edit_or_delete_under_session_auth(self):
        self.assertTrue(self.api.login(username="other_t", password=PASSWORD))
        res = self.api.patch(
            f"/api/reviews/{self.review.pk}/", {"rating": 1}, format="json"
        )
        self.assertIn(res.status_code, (403, 404))
        res = self.api.delete(f"/api/reviews/{self.review.pk}/")
        self.assertIn(res.status_code, (403, 404))
        self.review.refresh_from_db()
        self.assertEqual(self.review.text, "mine")

    def test_anonymous_cannot_edit_or_delete(self):
        res = self.api.patch(
            f"/api/reviews/{self.review.pk}/", {"rating": 1}, format="json"
        )
        self.assertIn(res.status_code, (401, 403))
        res = self.api.delete(f"/api/reviews/{self.review.pk}/")
        self.assertIn(res.status_code, (401, 403))
        self.assertTrue(Review.objects.filter(pk=self.review.pk).exists())

    def test_review_author_cannot_be_forged_on_create(self):
        """A client-supplied ``user`` must be ignored in favour of the caller."""
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.co_buyer)}")
        res = self.api.post(
            "/api/reviews/",
            {"product": self.bought.pk, "rating": 4, "text": "co", "user": self.other.pk},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        created = Review.objects.get(pk=res.data["id"])
        self.assertEqual(created.user, self.co_buyer)


class ReviewVerifiedBadgeTests(ShopFixturesMixin, TestCase):
    """``verified_purchase`` must track real orders, not mere authorship."""

    def setUp(self):
        self.api = APIClient()

    def test_badge_true_only_for_reviews_backed_by_an_order(self):
        backed = Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="real"
        )
        unbacked = Review.objects.create(
            user=self.other, product=self.bought, rating=2, text="ghost"
        )
        res = self.api.get("/api/reviews/", {"product": self.bought.slug})
        self.assertEqual(res.status_code, 200)
        flags = {row["id"]: row["verified_purchase"] for row in res.data["results"]}
        self.assertTrue(flags[backed.pk])
        self.assertFalse(flags[unbacked.pk])

    def test_badge_drops_when_the_backing_order_is_cancelled(self):
        review = Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="real"
        )
        res = self.api.get("/api/reviews/", {"product": self.bought.slug})
        flags = {row["id"]: row["verified_purchase"] for row in res.data["results"]}
        self.assertTrue(flags[review.pk])

        self.buyer_order.status = Order.Status.CANCELLED
        self.buyer_order.save(update_fields=["status"])

        res = self.api.get("/api/reviews/", {"product": self.bought.slug})
        flags = {row["id"]: row["verified_purchase"] for row in res.data["results"]}
        self.assertFalse(flags[review.pk])

    def test_badge_is_per_product_not_per_user(self):
        """Buying one lot must not verify a review on a different lot."""
        place_order(self.other, self.extra)
        stray = Review.objects.create(
            user=self.other, product=self.bought, rating=3, text="wrong lot"
        )
        res = self.api.get("/api/reviews/", {"product": self.bought.slug})
        flags = {row["id"]: row["verified_purchase"] for row in res.data["results"]}
        self.assertFalse(flags[stray.pk])

    def test_html_badge_matches_api_badge(self):
        Review.objects.create(user=self.buyer, product=self.bought, rating=5, text="real")
        Review.objects.create(user=self.other, product=self.bought, rating=2, text="ghost")
        res = self.client.get(reverse("catalog-detail", args=[self.bought.slug]))
        self.assertEqual(res.status_code, 200)
        verified = {row["obj"].user.username: row["verified"] for row in res.context["reviews"]}
        self.assertTrue(verified["buyer_t"])
        self.assertFalse(verified["other_t"])


class ReviewHtmlViewRejectsBearerTokenTests(ShopFixturesMixin, TestCase):
    """The session-backed HTML view must not honour API credentials."""

    def test_bearer_token_alone_cannot_post_a_review(self):
        res = self.client.post(
            reverse("catalog-review", args=[self.bought.slug]),
            {"rating": 5, "text": "token only"},
            HTTP_AUTHORIZATION=f"Bearer {jwt_for(self.buyer)}",
        )
        self.assertEqual(res.status_code, 302)
        self.assertIn("/accounts/login", res.url)
        self.assertEqual(Review.objects.count(), 0)
