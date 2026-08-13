import json
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST
from rest_framework import viewsets

from accounts.audit import log_audit
from accounts.models import AuditEvent
from accounts.permissions import IsStaffOrReadOnly
from orders.models import Order, OrderItem
from reviews.models import Review

from .forms import OrderQuantityForm, ReviewForm
from .models import (
    AtelierService,
    Category,
    FAQItem,
    Product,
    SiteSettings,
    Testimonial,
    WishlistItem,
)
from .purchases import user_has_purchased
from .serializers import CategorySerializer, ProductSerializer

CATALOG_PAGE_SIZE = 6


def _wants_json(request):
    accept = request.headers.get("Accept", "")
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in accept
    )


def _json_error(message, status=400, **extra):
    payload = {"ok": False, "error": message}
    payload.update(extra)
    return JsonResponse(payload, status=status)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsStaffOrReadOnly]
    lookup_field = "slug"


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsStaffOrReadOnly]
    lookup_field = "slug"

    def get_queryset(self):
        qs = Product.objects.select_related("category").prefetch_related("reviews")
        category = self.request.query_params.get("category")
        if category:
            qs = qs.filter(category__slug=category)
        q = self.request.query_params.get("q")
        if q:
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(brand__icontains=q)
                | Q(description__icontains=q)
            )
        active = self.request.query_params.get("active")
        if active in ("1", "true", "True"):
            qs = qs.filter(is_active=True)
        return qs


def home(request):
    site = SiteSettings.load()
    featured = (
        Product.objects.filter(is_active=True, is_featured=True)
        .select_related("category")
        .order_by("-price")[:3]
    )
    if featured.count() < 3:
        featured = (
            Product.objects.filter(is_active=True)
            .select_related("category")
            .order_by("-price")[:3]
        )
    stats = {
        "lots_count": Product.objects.filter(is_active=True).count(),
        "categories_count": Category.objects.count(),
        "reviews_avg": Review.objects.aggregate(a=Avg("rating"))["a"],
        "orders_count": Order.objects.exclude(status=Order.Status.CANCELLED).count(),
    }
    if stats["reviews_avg"] is not None:
        stats["reviews_avg"] = round(float(stats["reviews_avg"]), 1)
    return render(
        request,
        "home.html",
        {
            "site": site,
            "categories": Category.objects.all(),
            "featured": featured,
            "services": AtelierService.objects.filter(is_active=True),
            "testimonials": Testimonial.objects.filter(is_active=True),
            "faq_items": FAQItem.objects.filter(is_active=True),
            "landing_stats": stats,
        },
    )


def _parse_decimal(value):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return Decimal(value)
    except (InvalidOperation, ValueError):
        return None


def _filtered_products(request):
    q = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    sort = request.GET.get("sort", "newest").strip() or "newest"
    price_min = _parse_decimal(request.GET.get("price_min"))
    price_max = _parse_decimal(request.GET.get("price_max"))

    products = Product.objects.filter(is_active=True).select_related("category")
    if q:
        products = products.filter(
            Q(name__icontains=q)
            | Q(brand__icontains=q)
            | Q(description__icontains=q)
        )
    if category_slug:
        products = products.filter(category__slug=category_slug)
    if price_min is not None:
        products = products.filter(price__gte=price_min)
    if price_max is not None:
        products = products.filter(price__lte=price_max)

    sort_map = {
        "price_asc": ("price", "name"),
        "price_desc": ("-price", "name"),
        "newest": ("-created_at", "name"),
    }
    products = products.order_by(*sort_map.get(sort, sort_map["newest"]))
    return products, {
        "q": q,
        "selected_category": category_slug,
        "sort": sort,
        "price_min": request.GET.get("price_min", "").strip(),
        "price_max": request.GET.get("price_max", "").strip(),
    }


def catalog_list(request):
    products, filters = _filtered_products(request)
    paginator = Paginator(products, CATALOG_PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    wish_ids = set()
    if request.user.is_authenticated:
        wish_ids = set(
            WishlistItem.objects.filter(user=request.user).values_list(
                "product_id", flat=True
            )
        )

    context = {
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "categories": Category.objects.all(),
        "result_count": paginator.count,
        "querystring": query.urlencode(),
        "wish_ids": wish_ids,
        **filters,
    }

    if _wants_json(request):
        html = render_to_string(
            "catalog/_grid.html",
            context,
            request=request,
        )
        pager = render_to_string(
            "catalog/_pagination.html",
            context,
            request=request,
        )
        return JsonResponse(
            {
                "ok": True,
                "html": html,
                "pagination": pager,
                "result_count": paginator.count,
                "page": page_obj.number,
                "num_pages": paginator.num_pages,
            }
        )

    return render(request, "catalog/list.html", context)


def catalog_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("reviews__user"),
        slug=slug,
        is_active=True,
    )
    related = (
        Product.objects.filter(is_active=True, category=product.category)
        .exclude(pk=product.pk)
        .select_related("category")[:3]
    )
    reviews = [
        {"obj": r, "verified": user_has_purchased(r.user, product)}
        for r in product.reviews.all()
    ]
    user_review = None
    in_wishlist = False
    can_review = False
    if request.user.is_authenticated:
        user_review = Review.objects.filter(product=product, user=request.user).first()
        in_wishlist = WishlistItem.objects.filter(
            user=request.user, product=product
        ).exists()
        can_review = user_has_purchased(request.user, product)

    return render(
        request,
        "catalog/detail.html",
        {
            "product": product,
            "related": related,
            "reviews": reviews,
            "review_form": ReviewForm(instance=user_review) if can_review else None,
            "user_review": user_review,
            "can_review": can_review,
            "order_form": OrderQuantityForm(initial={"quantity": 1}),
            "in_wishlist": in_wishlist,
        },
    )


@login_required
@require_POST
@transaction.atomic
def place_order(request, slug):
    product = get_object_or_404(
        Product.objects.select_for_update(), slug=slug, is_active=True
    )
    form = OrderQuantityForm(request.POST)
    if not form.is_valid():
        if _wants_json(request):
            return _json_error("Перевірте кількість.", errors=form.errors)
        messages.error(request, "Перевірте кількість.")
        return redirect("catalog-detail", slug=slug)

    quantity = form.cleaned_data["quantity"]
    if product.stock < quantity:
        msg = f"Недостатньо залишку. Доступно: {product.stock}."
        if _wants_json(request):
            return _json_error(msg, status=409, stock=product.stock)
        messages.error(request, msg)
        return redirect("catalog-detail", slug=slug)

    total = product.price * quantity
    order = Order.objects.create(
        user=request.user,
        status=Order.Status.PENDING,
        note=f"Замовлення з вітрини: {product.slug}",
        total=total,
    )
    OrderItem.objects.create(
        order=order,
        product=product,
        quantity=quantity,
        unit_price=product.price,
    )
    product.stock -= quantity
    product.save(update_fields=["stock", "updated_at"])
    log_audit(
        AuditEvent.Action.ORDER_PLACED,
        user=request.user,
        request=request,
        object_type="order",
        object_id=order.pk,
        message=f"Замовлення #{order.pk}: {product.name} × {quantity}",
        metadata={"product": product.slug, "quantity": quantity},
    )

    if _wants_json(request):
        return JsonResponse(
            {
                "ok": True,
                "order_id": order.pk,
                "order_url": reverse("account-order-detail", kwargs={"pk": order.pk}),
                "stock": product.stock,
                "message": f"Замовлення #{order.pk} створено.",
            }
        )
    messages.success(request, f"Замовлення #{order.pk} створено.")
    return redirect("account-order-detail", pk=order.pk)


@login_required
@require_POST
def add_review(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    if not user_has_purchased(request.user, product):
        msg = "Відгук можна залишити лише після покупки цього лоту."
        if _wants_json(request):
            return _json_error(msg, status=403)
        messages.error(request, msg)
        return redirect("catalog-detail", slug=slug)

    existing = Review.objects.filter(product=product, user=request.user).first()
    form = ReviewForm(request.POST, instance=existing)
    if not form.is_valid():
        if _wants_json(request):
            return _json_error("Перевірте поля відгуку.", status=400, errors=form.errors)
        messages.error(request, "Не вдалося зберегти відгук.")
        return redirect("catalog-detail", slug=slug)

    review = form.save(commit=False)
    review.product = product
    review.user = request.user
    review.save()
    action = (
        AuditEvent.Action.REVIEW_UPDATED
        if existing
        else AuditEvent.Action.REVIEW_CREATED
    )
    log_audit(
        action,
        user=request.user,
        request=request,
        object_type="review",
        object_id=review.pk,
        message=f"Відгук на {product.slug}: {review.rating}/5",
    )

    if _wants_json(request):
        html = render_to_string(
            "catalog/_review_item.html",
            {"r": review, "verified": True},
            request=request,
        )
        return JsonResponse(
            {
                "ok": True,
                "review_id": review.pk,
                "html": html,
                "updated": bool(existing),
                "message": "Відгук збережено.",
            }
        )
    messages.success(request, "Відгук збережено.")
    return redirect("catalog-detail", slug=slug)


@login_required
@require_POST
def toggle_wishlist(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    item, created = WishlistItem.objects.get_or_create(
        user=request.user, product=product
    )
    if created:
        in_wishlist = True
        log_audit(
            AuditEvent.Action.WISHLIST_ADD,
            user=request.user,
            request=request,
            object_type="product",
            object_id=product.slug,
            message=f"В обране: {product.name}",
        )
        msg = f"«{product.name}» додано в обране."
    else:
        item.delete()
        in_wishlist = False
        log_audit(
            AuditEvent.Action.WISHLIST_REMOVE,
            user=request.user,
            request=request,
            object_type="product",
            object_id=product.slug,
            message=f"З обраного: {product.name}",
        )
        msg = f"«{product.name}» прибрано з обраного."

    count = WishlistItem.objects.filter(user=request.user).count()
    if _wants_json(request):
        return JsonResponse(
            {
                "ok": True,
                "in_wishlist": in_wishlist,
                "wishlist_count": count,
                "message": msg,
                "label": "Прибрати з обраного" if in_wishlist else "В обране",
            }
        )

    if created:
        messages.success(request, msg)
    else:
        messages.info(request, msg)
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url:
        return redirect(next_url)
    return redirect("catalog-detail", slug=slug)
