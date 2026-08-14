"""Dashboard access control and the honesty of the numbers it shows."""

from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditEvent, RequestLog, UserProfile
from catalog.models import WishlistItem
from catalog.testdata import PASSWORD, ShopFixturesMixin, place_order
from orders.models import Order
from reviews.models import Review

DASHBOARD_PATHS = [
    "account",
    "account-overview",
    "account-orders",
    "account-wishlist",
    "account-reviews",
    "account-profile",
    "account-security",
]


class DashboardAccessTests(ShopFixturesMixin, TestCase):
    """Every section is behind a login, and monitoring is behind staff."""

    def test_every_section_redirects_anonymous_to_login(self):
        for name in DASHBOARD_PATHS + ["staff-logs"]:
            with self.subTest(section=name):
                res = self.client.get(reverse(name))
                self.assertEqual(res.status_code, 302)
                self.assertIn("/accounts/login", res.url)

    def test_order_detail_also_redirects_anonymous(self):
        res = self.client.get(reverse("account-order-detail", args=[self.buyer_order.pk]))
        self.assertEqual(res.status_code, 302)
        self.assertIn("/accounts/login", res.url)

    def test_every_section_renders_for_a_logged_in_buyer(self):
        self.login_buyer()
        for name in DASHBOARD_PATHS:
            with self.subTest(section=name):
                res = self.client.get(reverse(name), follow=True)
                self.assertEqual(res.status_code, 200)

    def test_staff_log_view_is_403_for_a_buyer_and_200_for_staff(self):
        self.login_buyer()
        res = self.client.get(reverse("staff-logs"))
        self.assertEqual(res.status_code, 403)

        self.client.logout()
        self.login_as("staff_t")
        res = self.client.get(reverse("staff-logs"))
        self.assertEqual(res.status_code, 200)

    def test_monitoring_link_only_appears_for_staff(self):
        self.login_buyer()
        res = self.client.get(reverse("account-overview"))
        nav = dict(res.context["dashboard_nav"])
        self.assertNotIn("staff-logs", nav)

        self.client.logout()
        self.login_as("staff_t")
        res = self.client.get(reverse("account-overview"))
        nav = dict(res.context["dashboard_nav"])
        self.assertIn("staff-logs", nav)

    def test_profile_exists_from_signup_and_is_rebuilt_if_missing(self):
        self.assertTrue(UserProfile.objects.filter(user=self.buyer).exists())
        UserProfile.objects.filter(user=self.buyer).delete()

        self.login_buyer()
        res = self.client.get(reverse("account-overview"))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(UserProfile.objects.filter(user=self.buyer).exists())


class DashboardIsolationTests(ShopFixturesMixin, TestCase):
    """A signed-in user sees their own rows and nobody else's."""

    def setUp(self):
        self.other_order = place_order(self.other, self.extra, note="other-only")

    def test_orders_section_lists_only_own_orders(self):
        self.login_buyer()
        res = self.client.get(reverse("account-orders"))
        self.assertEqual(res.status_code, 200)
        ids = {o.pk for o in res.context["orders"]}
        self.assertEqual(ids, {self.buyer_order.pk})

    def test_direct_hit_on_another_users_order_id_is_404(self):
        self.login_buyer()
        res = self.client.get(
            reverse("account-order-detail", args=[self.other_order.pk])
        )
        self.assertEqual(res.status_code, 404)

    def test_own_order_detail_renders(self):
        self.login_buyer()
        res = self.client.get(
            reverse("account-order-detail", args=[self.buyer_order.pk])
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context["order"].pk, self.buyer_order.pk)

    def test_wishlist_is_per_user(self):
        WishlistItem.objects.create(user=self.buyer, product=self.bought)
        WishlistItem.objects.create(user=self.other, product=self.extra)

        self.login_buyer()
        res = self.client.get(reverse("account-wishlist"))
        self.assertEqual(res.status_code, 200)
        products = {item.product_id for item in res.context["items"]}
        self.assertEqual(products, {self.bought.pk})

    def test_wishlist_toggle_requires_login_and_scopes_to_the_owner(self):
        url = reverse("catalog-wishlist", args=[self.bought.slug])
        res = self.client.post(url)
        self.assertEqual(res.status_code, 302)
        self.assertIn("/accounts/login", res.url)
        self.assertEqual(WishlistItem.objects.count(), 0)

        self.login_buyer()
        self.client.post(url)
        self.assertTrue(
            WishlistItem.objects.filter(user=self.buyer, product=self.bought).exists()
        )
        self.assertFalse(
            WishlistItem.objects.filter(user=self.other, product=self.bought).exists()
        )

        # Toggling again removes it, and only for this user.
        self.client.post(url)
        self.assertFalse(
            WishlistItem.objects.filter(user=self.buyer, product=self.bought).exists()
        )

    def test_reviews_section_lists_only_own_reviews(self):
        mine = Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="mine"
        )
        Review.objects.create(
            user=self.co_buyer, product=self.bought, rating=4, text="theirs"
        )
        self.login_buyer()
        res = self.client.get(reverse("account-reviews"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual({row["obj"].pk for row in res.context["reviews"]}, {mine.pk})

    def test_reviews_section_renders_and_marks_verified_purchases(self):
        """This page 500'd while the template expected rows the view never built."""
        backed = Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="backed"
        )
        unbacked = Review.objects.create(
            user=self.buyer, product=self.unbought, rating=2, text="unbacked"
        )
        self.login_buyer()
        res = self.client.get(reverse("account-reviews"))
        self.assertEqual(res.status_code, 200)
        verified = {row["obj"].pk: row["verified"] for row in res.context["reviews"]}
        self.assertTrue(verified[backed.pk])
        self.assertFalse(verified[unbacked.pk])
        self.assertContains(res, "Перевірена купівля", count=1)

    def test_cannot_delete_another_users_review_from_the_dashboard(self):
        victim = Review.objects.create(
            user=self.co_buyer, product=self.bought, rating=4, text="theirs"
        )
        self.login_buyer()
        res = self.client.post(
            reverse("account-reviews"), {"review_id": victim.pk, "action": "delete"}
        )
        self.assertEqual(res.status_code, 404)
        self.assertTrue(Review.objects.filter(pk=victim.pk).exists())

    def test_cannot_edit_another_users_review_from_the_dashboard(self):
        victim = Review.objects.create(
            user=self.co_buyer, product=self.bought, rating=4, text="theirs"
        )
        self.login_buyer()
        res = self.client.post(
            reverse("account-reviews"),
            {"review_id": victim.pk, "rating": 1, "text": "hijack"},
        )
        self.assertEqual(res.status_code, 404)
        victim.refresh_from_db()
        self.assertEqual(victim.text, "theirs")

    def test_can_edit_own_review_from_the_dashboard(self):
        mine = Review.objects.create(
            user=self.buyer, product=self.bought, rating=5, text="mine"
        )
        self.login_buyer()
        res = self.client.post(
            reverse("account-reviews"),
            {"review_id": mine.pk, "rating": 2, "text": "updated"},
        )
        self.assertEqual(res.status_code, 302)
        mine.refresh_from_db()
        self.assertEqual(mine.rating, 2)
        self.assertEqual(mine.text, "updated")

    def test_staff_log_rows_are_visible_to_staff(self):
        RequestLog.objects.create(
            path="/catalog/", method="GET", status_code=200, duration_ms=12, user=self.buyer
        )
        self.login_as("staff_t")
        res = self.client.get(reverse("staff-logs"))
        self.assertEqual(res.status_code, 200)
        self.assertGreaterEqual(res.context["log_volume"], 1)


class DashboardStatisticsTests(ShopFixturesMixin, TestCase):
    """Overview numbers must equal what the database holds for that user."""

    def setUp(self):
        # Noise belonging to someone else: none of it may leak into buyer stats.
        place_order(self.other, self.extra, quantity=2)
        WishlistItem.objects.create(user=self.other, product=self.bought)
        Review.objects.create(user=self.other, product=self.extra, rating=1, text="noise")

        WishlistItem.objects.create(user=self.buyer, product=self.unbought)
        WishlistItem.objects.create(user=self.buyer, product=self.extra)
        Review.objects.create(user=self.buyer, product=self.bought, rating=4, text="mine")
        self.login_buyer()

    def test_counts_and_totals_match_the_database(self):
        res = self.client.get(reverse("account-overview"))
        self.assertEqual(res.status_code, 200)

        orders = Order.objects.filter(user=self.buyer).exclude(
            status=Order.Status.CANCELLED
        )
        self.assertEqual(res.context["order_count"], orders.count())
        self.assertEqual(
            res.context["total_spent"], sum((o.total for o in orders), Decimal("0"))
        )
        self.assertEqual(res.context["wishlist_count"], 2)
        self.assertEqual(res.context["review_count"], 1)
        self.assertEqual(res.context["avg_rating"], 4.0)

    def test_cancelled_orders_are_excluded_from_spend(self):
        res = self.client.get(reverse("account-overview"))
        spent_before = res.context["total_spent"]
        count_before = res.context["order_count"]

        cancelled = place_order(
            self.buyer, self.extra, status=Order.Status.CANCELLED, note="cancelled"
        )
        res = self.client.get(reverse("account-overview"))
        self.assertEqual(res.context["total_spent"], spent_before)
        self.assertEqual(res.context["order_count"], count_before)
        self.assertNotIn(
            cancelled.pk, {o.pk for o in Order.objects.filter(user=self.buyer).exclude(
                status=Order.Status.CANCELLED
            )}
        )

    def test_another_users_activity_never_appears(self):
        res = self.client.get(reverse("account-overview"))
        self.assertEqual(res.context["order_count"], 1)
        self.assertEqual(res.context["total_spent"], self.buyer_order.total)
        self.assertEqual(res.context["review_count"], 1)
        self.assertEqual(res.context["wishlist_count"], 2)

    def test_spend_chart_covers_six_months_and_sums_to_the_total(self):
        res = self.client.get(reverse("account-overview"))
        chart = res.context["chart_spend"]
        self.assertEqual(len(chart), 6)

        expected = sum(
            (o.total for o in Order.objects.filter(user=self.buyer).exclude(
                status=Order.Status.CANCELLED
            )),
            Decimal("0"),
        )
        self.assertEqual(Decimal(str(sum(row["total"] for row in chart))), expected)

    def test_current_month_bucket_holds_this_months_spend(self):
        res = self.client.get(reverse("account-overview"))
        chart = res.context["chart_spend"]
        this_month = timezone.now().strftime("%Y-%m")
        current = next(row for row in chart if row["key"] == this_month)
        self.assertEqual(Decimal(str(current["total"])), self.buyer_order.total)
        self.assertEqual(chart[-1]["key"], this_month)

    def test_chart_bars_are_scaled_against_the_largest_month(self):
        res = self.client.get(reverse("account-overview"))
        chart = res.context["chart_spend"]
        tallest = max(chart, key=lambda row: row["total"])
        self.assertEqual(tallest["bar_height"], 110)
        self.assertEqual(tallest["bar_y"], 10)
        for row in chart:
            with self.subTest(month=row["key"]):
                self.assertEqual(row["bar_y"], 120 - row["bar_height"])
                if not row["total"]:
                    self.assertEqual(row["bar_height"], 0)

    def test_category_chart_counts_only_this_users_items(self):
        res = self.client.get(reverse("account-overview"))
        categories = {row["name"]: row["count"] for row in res.context["chart_categories"]}
        self.assertEqual(categories, {self.cat_mech.name: 1})
        self.assertEqual(res.context["chart_categories"][0]["pct"], 100)

    def test_recent_order_is_the_users_latest(self):
        newer = place_order(self.buyer, self.extra, note="newest")
        res = self.client.get(reverse("account-overview"))
        self.assertEqual(res.context["recent_order"].pk, newer.pk)

    def test_recent_activity_shows_only_this_users_audit_events(self):
        AuditEvent.objects.create(action=AuditEvent.Action.LOGIN, user=self.buyer)
        AuditEvent.objects.create(action=AuditEvent.Action.LOGIN, user=self.other)
        res = self.client.get(reverse("account-overview"))
        owners = {event.user_id for event in res.context["recent_activity"]}
        self.assertEqual(owners, {self.buyer.pk})


class DashboardJsonStatsTests(ShopFixturesMixin, TestCase):
    """The JSON branch of the overview must answer, not crash."""

    def setUp(self):
        WishlistItem.objects.create(user=self.buyer, product=self.unbought)
        Review.objects.create(user=self.buyer, product=self.bought, rating=5, text="x")
        self.login_buyer()

    def test_json_overview_returns_stats_not_a_server_error(self):
        res = self.client.get(
            reverse("account-overview"), HTTP_X_REQUESTED_WITH="XMLHttpRequest"
        )
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertEqual(payload["order_count"], 1)
        self.assertEqual(Decimal(payload["total_spent"]), self.buyer_order.total)
        self.assertEqual(payload["wishlist_count"], 1)
        self.assertEqual(payload["review_count"], 1)
        self.assertEqual(payload["avg_rating"], 5.0)
        self.assertEqual(payload["recent_order"]["id"], self.buyer_order.pk)

    def test_json_overview_honours_the_accept_header(self):
        res = self.client.get(reverse("account-overview"), HTTP_ACCEPT="application/json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "application/json")

    def test_money_is_formatted_for_display(self):
        res = self.client.get(
            reverse("account-overview"), HTTP_X_REQUESTED_WITH="XMLHttpRequest"
        )
        display = res.json()["total_spent_display"]
        self.assertNotIn(".00", display)
        self.assertTrue(display.startswith("1"))

    def test_json_overview_is_still_login_gated(self):
        self.client.logout()
        res = self.client.get(
            reverse("account-overview"), HTTP_X_REQUESTED_WITH="XMLHttpRequest"
        )
        self.assertEqual(res.status_code, 302)
        self.assertIn("/accounts/login", res.url)


class ProfileAndSecurityTests(ShopFixturesMixin, TestCase):
    def test_profile_edits_persist_to_user_and_profile(self):
        self.login_buyer()
        res = self.client.post(
            reverse("account-profile"),
            {
                "display_name": "Колекціонер",
                "phone": "+380000000000",
                "city": "Київ",
                "delivery_notes": "",
                "accent_color": "#123456",
                "first_name": "Лео",
                "last_name": "Ткач",
                "email": "new@test.local",
            },
        )
        self.assertEqual(res.status_code, 302)
        self.buyer.refresh_from_db()
        self.assertEqual(self.buyer.first_name, "Лео")
        self.assertEqual(self.buyer.email, "new@test.local")
        self.assertEqual(self.buyer.profile.city, "Київ")

    def test_a_user_cannot_edit_another_users_profile(self):
        self.login_buyer()
        original = self.other.email
        self.client.post(
            reverse("account-profile"),
            {
                "display_name": "x",
                "phone": "",
                "city": "",
                "delivery_notes": "",
                "accent_color": "#000000",
                "email": "stolen@test.local",
            },
        )
        self.other.refresh_from_db()
        self.assertEqual(self.other.email, original)

    def test_password_change_requires_the_current_password(self):
        self.login_buyer()
        res = self.client.post(
            reverse("account-security"),
            {
                "old_password": "wrong-password",
                "new_password1": "brand-new-pass-42",
                "new_password2": "brand-new-pass-42",
            },
        )
        self.assertEqual(res.status_code, 200)
        self.buyer.refresh_from_db()
        self.assertTrue(self.buyer.check_password(PASSWORD))

    def test_password_change_succeeds_and_keeps_the_session(self):
        self.login_buyer()
        res = self.client.post(
            reverse("account-security"),
            {
                "old_password": PASSWORD,
                "new_password1": "brand-new-pass-42",
                "new_password2": "brand-new-pass-42",
            },
        )
        self.assertEqual(res.status_code, 302)
        self.buyer.refresh_from_db()
        self.assertTrue(self.buyer.check_password("brand-new-pass-42"))
        self.assertEqual(self.client.get(reverse("account-security")).status_code, 200)


class AuditTrailTests(ShopFixturesMixin, TestCase):
    """Business events land in the audit log against the right user."""

    def test_placing_an_order_writes_an_audit_event(self):
        self.login_buyer()
        self.client.post(
            reverse("catalog-order", args=[self.unbought.slug]), {"quantity": 1}
        )
        event = AuditEvent.objects.filter(
            action=AuditEvent.Action.ORDER_PLACED, user=self.buyer
        ).first()
        self.assertIsNotNone(event)

    def test_review_creation_and_update_are_distinguished(self):
        self.login_buyer()
        url = reverse("catalog-review", args=[self.bought.slug])
        self.client.post(url, {"rating": 5, "text": "first"})
        self.client.post(url, {"rating": 3, "text": "second"})
        actions = list(
            AuditEvent.objects.filter(user=self.buyer)
            .order_by("created_at")
            .values_list("action", flat=True)
        )
        self.assertIn(AuditEvent.Action.REVIEW_CREATED, actions)
        self.assertIn(AuditEvent.Action.REVIEW_UPDATED, actions)

    def test_requests_are_logged_with_their_status(self):
        self.login_buyer()
        self.client.get(reverse("account-overview"))
        self.assertTrue(
            RequestLog.objects.filter(
                path="/account/overview/", status_code=200, user=self.buyer
            ).exists()
        )

    def test_static_asset_paths_are_not_logged(self):
        before = RequestLog.objects.count()
        self.client.get("/static/css/relikt.css")
        self.assertEqual(RequestLog.objects.count(), before)
