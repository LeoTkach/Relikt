import json
from collections import Counter, defaultdict
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Sum
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.forms import ReviewForm
from catalog.models import WishlistItem
from catalog.purchases import user_has_purchased
from catalog.templatetags.relikt_fmt import uah
from orders.models import Order, OrderItem
from reviews.models import Review

from .audit import log_audit
from .forms import (
    ProfileForm,
    ReliktAuthenticationForm,
    ReliktPasswordChangeForm,
    ReliktRegisterForm,
)
from .models import AuditEvent, RequestLog, UserProfile
from .serializers import RegisterSerializer, UserSerializer

User = get_user_model()

DASHBOARD_NAV = [
    ("account-overview", "Огляд"),
    ("account-orders", "Замовлення"),
    ("account-wishlist", "Обране"),
    ("account-reviews", "Відгуки"),
    ("account-profile", "Профіль"),
    ("account-security", "Безпека"),
]


def _wants_json(request):
    accept = request.headers.get("Accept", "")
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in accept
        or request.content_type == "application/json"
    )


def _dashboard_context(request, active):
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={
            "display_name": request.user.get_full_name() or request.user.username,
            "role": UserProfile.Role.STAFF
            if request.user.is_staff
            else UserProfile.Role.BUYER,
        },
    )
    nav = list(DASHBOARD_NAV)
    if request.user.is_staff:
        nav.append(("staff-logs", "Моніторинг"))
    return {
        "dashboard_nav": nav,
        "dashboard_active": active,
        "profile": profile,
        "user_role": profile.get_role_display(),
    }


def _overview_stats(user):
    orders = Order.objects.filter(user=user).exclude(status=Order.Status.CANCELLED)
    order_count = orders.count()
    total_spent = orders.aggregate(s=Sum("total"))["s"] or Decimal("0")
    wishlist_count = WishlistItem.objects.filter(user=user).count()
    reviews = Review.objects.filter(user=user)
    review_count = reviews.count()
    avg_rating = reviews.aggregate(a=Avg("rating"))["a"]
    recent_order = (
        orders.prefetch_related("items__product").order_by("-created_at").first()
    )

    months = []
    spend_map = {
        row["month"].strftime("%Y-%m"): float(row["total"] or 0)
        for row in orders.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("total"))
        .order_by("month")
        if row["month"]
    }
    now = timezone.now()
    cursor = now.replace(day=1)
    month_points = []
    for _ in range(6):
        month_points.append(cursor)
        cursor = (cursor - timedelta(days=1)).replace(day=1)
    month_points.reverse()
    max_total = (
        max((spend_map.get(dt.strftime("%Y-%m"), 0.0) for dt in month_points), default=0.0)
        or 1.0
    )
    for idx, dt in enumerate(month_points):
        key = dt.strftime("%Y-%m")
        total = spend_map.get(key, 0.0)
        height = int(round((total / max_total) * 110)) if total else 0
        months.append(
            {
                "key": key,
                "label": dt.strftime("%m.%Y"),
                "total": total,
                "bar_height": height,
                "bar_y": 120 - height,
                "bar_x": 20 + idx * 55,
            }
        )

    cat_rows = (
        OrderItem.objects.filter(order__user=user)
        .exclude(order__status=Order.Status.CANCELLED)
        .values("product__category__name")
        .annotate(c=Count("id"))
        .order_by("-c")
    )
    categories = [
        {"name": r["product__category__name"] or "Інше", "count": r["c"]}
        for r in cat_rows
    ]
    cat_max = max((c["count"] for c in categories), default=0) or 1
    for row in categories:
        row["pct"] = int(round((row["count"] / cat_max) * 100))

    recent_activity = (
        AuditEvent.objects.filter(user=user)
        .order_by("-created_at")[:6]
    )
    spend_period_total = sum(m["total"] for m in months)

    return {
        "order_count": order_count,
        "total_spent": total_spent,
        "wishlist_count": wishlist_count,
        "review_count": review_count,
        "avg_rating": round(float(avg_rating), 1) if avg_rating else None,
        "recent_order": recent_order,
        "chart_spend": months,
        "chart_categories": categories,
        "chart_cat_max": cat_max,
        "chart_spend_max": max_total,
        "spend_period_total": spend_period_total,
        "recent_activity": recent_activity,
    }


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ReliktLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = ReliktAuthenticationForm
    redirect_authenticated_user = True


class ReliktLogoutView(LogoutView):
    next_page = reverse_lazy("home")


class ReliktRegisterView(CreateView):
    form_class = ReliktRegisterForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("account-overview")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("account-overview")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        log_audit(
            AuditEvent.Action.REGISTER,
            user=self.object,
            request=self.request,
            message=f"Реєстрація: {self.object.username}",
        )
        messages.success(self.request, "Акаунт створено. Ласкаво просимо.")
        return response


class LabPasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset_form.html"
    email_template_name = "accounts/password_reset_email.txt"
    subject_template_name = "accounts/password_reset_subject.txt"
    success_url = reverse_lazy("password_reset_done")

    def form_valid(self, form):
        email = form.cleaned_data["email"]
        if settings.DEBUG:
            links = []
            for user in form.get_users(email):
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                path = reverse(
                    "password_reset_confirm",
                    kwargs={"uidb64": uid, "token": token},
                )
                links.append(self.request.build_absolute_uri(path))
            self.request.session["debug_reset_links"] = links
            self.request.session["debug_reset_email"] = email
        log_audit(
            AuditEvent.Action.PASSWORD_RESET,
            request=self.request,
            message=f"Запит скидання пароля: {email}",
            metadata={"email": email},
        )
        return super().form_valid(form)


class LabPasswordResetDoneView(PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if settings.DEBUG:
            ctx["debug_reset_links"] = self.request.session.pop("debug_reset_links", [])
            ctx["debug_reset_email"] = self.request.session.pop("debug_reset_email", "")
            ctx["show_debug_reset"] = True
        else:
            ctx["show_debug_reset"] = False
        return ctx


class LabPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("password_reset_complete")


class LabPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"


@login_required
def account_overview(request):
    stats = _overview_stats(request.user)
    ctx = _dashboard_context(request, "account-overview")
    ctx.update(stats)
    if _wants_json(request):
        return JsonResponse(
            {
                "order_count": stats["order_count"],
                "total_spent": str(stats["total_spent"]),
                "total_spent_display": uah(stats["total_spent"]),
                "wishlist_count": stats["wishlist_count"],
                "review_count": stats["review_count"],
                "avg_rating": stats["avg_rating"],
                "chart_spend": stats["chart_spend"],
                "chart_categories": stats["chart_categories"],
                "recent_order": (
                    {
                        "id": stats["recent_order"].pk,
                        "total": str(stats["recent_order"].total),
                        "status": stats["recent_order"].get_status_display(),
                    }
                    if stats["recent_order"]
                    else None
                ),
            }
        )
    return render(request, "accounts/dashboard/overview.html", ctx)


@login_required
def account_orders(request):
    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related("items__product")
        .order_by("-created_at")
    )
    ctx = _dashboard_context(request, "account-orders")
    ctx["orders"] = orders
    return render(request, "accounts/dashboard/orders.html", ctx)


@login_required
def account_order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.prefetch_related("items__product__category"),
        pk=pk,
        user=request.user,
    )
    ctx = _dashboard_context(request, "account-orders")
    ctx["order"] = order
    return render(request, "accounts/dashboard/order_detail.html", ctx)


@login_required
def account_wishlist(request):
    items = (
        WishlistItem.objects.filter(user=request.user)
        .select_related("product", "product__category")
        .order_by("-created_at")
    )
    ctx = _dashboard_context(request, "account-wishlist")
    ctx["items"] = items
    return render(request, "accounts/dashboard/wishlist.html", ctx)


@login_required
@require_http_methods(["GET", "POST"])
def account_reviews(request):
    reviews = (
        Review.objects.filter(user=request.user)
        .select_related("product")
        .order_by("-created_at")
    )
    ctx = _dashboard_context(request, "account-reviews")
    # Same row shape as the product page, so the verified badge stays truthful.
    ctx["reviews"] = [
        {"obj": review, "verified": user_has_purchased(request.user, review.product)}
        for review in reviews
    ]
    if request.method == "POST":
        review_id = request.POST.get("review_id")
        review = get_object_or_404(Review, pk=review_id, user=request.user)
        if request.POST.get("action") == "delete":
            review.delete()
            messages.success(request, "Відгук видалено.")
            return redirect("account-reviews")
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid() and user_has_purchased(request.user, review.product):
            form.save()
            log_audit(
                AuditEvent.Action.REVIEW_UPDATED,
                user=request.user,
                request=request,
                object_type="review",
                object_id=review.pk,
                message=f"Оновлено відгук #{review.pk}",
            )
            messages.success(request, "Відгук оновлено.")
        else:
            messages.error(request, "Не вдалося оновити відгук.")
        return redirect("account-reviews")
    return render(request, "accounts/dashboard/reviews.html", ctx)


@login_required
@require_http_methods(["GET", "POST"])
def account_profile(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileForm(request.POST, user=request.user, instance=profile)
        if form.is_valid():
            form.save()
            log_audit(
                AuditEvent.Action.PROFILE_UPDATE,
                user=request.user,
                request=request,
                message="Оновлено профіль",
            )
            messages.success(request, "Профіль збережено.")
            return redirect("account-profile")
    else:
        form = ProfileForm(user=request.user, instance=profile)
    ctx = _dashboard_context(request, "account-profile")
    ctx["profile_form"] = form
    return render(request, "accounts/dashboard/profile.html", ctx)


@login_required
@require_http_methods(["GET", "POST"])
def account_security(request):
    if request.method == "POST":
        form = ReliktPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, form.user)
            messages.success(request, "Пароль змінено.")
            return redirect("account-security")
    else:
        form = ReliktPasswordChangeForm(request.user)
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={
            "display_name": request.user.get_full_name() or request.user.username,
            "role": UserProfile.Role.STAFF
            if request.user.is_staff
            else UserProfile.Role.BUYER,
        },
    )
    recent_logins = AuditEvent.objects.filter(
        user=request.user,
        action__in=[AuditEvent.Action.LOGIN, AuditEvent.Action.LOGOUT],
    ).order_by("-created_at")[:12]
    ctx = _dashboard_context(request, "account-security")
    ctx.update(
        {
            "password_form": form,
            "email_confirmed": profile.email_confirmed,
            "last_login": request.user.last_login,
            "date_joined": request.user.date_joined,
            "recent_logins": recent_logins,
        }
    )
    return render(request, "accounts/dashboard/security.html", ctx)


@login_required
def staff_logs(request):
    if not request.user.is_staff:
        raise PermissionDenied
    req_qs = RequestLog.objects.select_related("user").all()
    audit_qs = AuditEvent.objects.select_related("user").all()

    user_q = request.GET.get("user", "").strip()
    status_q = request.GET.get("status", "").strip()
    date_from = request.GET.get("from", "").strip()
    date_to = request.GET.get("to", "").strip()

    if user_q:
        req_qs = req_qs.filter(user__username__icontains=user_q)
        audit_qs = audit_qs.filter(user__username__icontains=user_q)
    if status_q.isdigit():
        req_qs = req_qs.filter(status_code=int(status_q))
    if date_from:
        req_qs = req_qs.filter(created_at__date__gte=date_from)
        audit_qs = audit_qs.filter(created_at__date__gte=date_from)
    if date_to:
        req_qs = req_qs.filter(created_at__date__lte=date_to)
        audit_qs = audit_qs.filter(created_at__date__lte=date_to)

    req_page = Paginator(req_qs, 25).get_page(request.GET.get("page"))
    audit_page = Paginator(audit_qs, 25).get_page(request.GET.get("apage"))

    summary = req_qs.aggregate(
        volume=Count("id"),
        avg_ms=Avg("duration_ms"),
    )
    ctx = _dashboard_context(request, "staff-logs")
    ctx.update(
        {
            "request_page": req_page,
            "audit_page": audit_page,
            "filter_user": user_q,
            "filter_status": status_q,
            "filter_from": date_from,
            "filter_to": date_to,
            "log_volume": summary["volume"] or 0,
            "log_avg_ms": round(summary["avg_ms"] or 0, 1),
        }
    )
    return render(request, "accounts/dashboard/staff_logs.html", ctx)


# Back-compat redirect
@login_required
def account(request):
    return redirect("account-overview")
