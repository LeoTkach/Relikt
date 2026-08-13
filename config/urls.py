from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.views import (
    LabPasswordResetCompleteView,
    LabPasswordResetConfirmView,
    LabPasswordResetDoneView,
    LabPasswordResetView,
    MeView,
    RegisterView,
    ReliktLoginView,
    ReliktLogoutView,
    ReliktRegisterView,
    account,
    account_order_detail,
    account_orders,
    account_overview,
    account_profile,
    account_reviews,
    account_security,
    account_wishlist,
    staff_logs,
)
from catalog.views import (
    CategoryViewSet,
    ProductViewSet,
    add_review,
    catalog_detail,
    catalog_list,
    home,
    place_order,
    toggle_wishlist,
)
from orders.views import OrderViewSet
from reviews.views import ReviewViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("products", ProductViewSet, basename="product")
router.register("orders", OrderViewSet, basename="order")
router.register("reviews", ReviewViewSet, basename="review")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", home, name="home"),
    path("catalog/", catalog_list, name="catalog-list"),
    path("catalog/<slug:slug>/", catalog_detail, name="catalog-detail"),
    path("catalog/<slug:slug>/order/", place_order, name="catalog-order"),
    path("catalog/<slug:slug>/review/", add_review, name="catalog-review"),
    path("catalog/<slug:slug>/wishlist/", toggle_wishlist, name="catalog-wishlist"),
    path("account/", account, name="account"),
    path("account/overview/", account_overview, name="account-overview"),
    path("account/orders/", account_orders, name="account-orders"),
    path("account/orders/<int:pk>/", account_order_detail, name="account-order-detail"),
    path("account/wishlist/", account_wishlist, name="account-wishlist"),
    path("account/reviews/", account_reviews, name="account-reviews"),
    path("account/profile/", account_profile, name="account-profile"),
    path("account/security/", account_security, name="account-security"),
    path("account/logs/", staff_logs, name="staff-logs"),
    path("accounts/login/", ReliktLoginView.as_view(), name="login"),
    path("accounts/logout/", ReliktLogoutView.as_view(), name="logout"),
    path("accounts/register/", ReliktRegisterView.as_view(), name="register"),
    path("accounts/password-reset/", LabPasswordResetView.as_view(), name="password_reset"),
    path(
        "accounts/password-reset/done/",
        LabPasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "accounts/reset/<uidb64>/<token>/",
        LabPasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "accounts/reset/done/",
        LabPasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    path("api/", include(router.urls)),
    path("api/auth/register/", RegisterView.as_view(), name="auth-register"),
    path("api/auth/login/", TokenObtainPairView.as_view(), name="auth-login"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("api/auth/me/", MeView.as_view(), name="auth-me"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
