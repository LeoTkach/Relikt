from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import viewsets

from accounts.permissions import IsStaffOrReadOnly
from orders.models import Order, OrderItem

from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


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
    categories = Category.objects.all()
    featured = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .order_by("-price")[:3]
    )
    recent = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .order_by("-created_at")[:4]
    )
    return render(
        request,
        "home.html",
        {
            "categories": categories,
            "featured": featured,
            "recent": recent,
        },
    )


def catalog_list(request):
    q = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()

    products = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .order_by("brand", "name")
    )
    if q:
        products = products.filter(
            Q(name__icontains=q)
            | Q(brand__icontains=q)
            | Q(description__icontains=q)
        )
    if category_slug:
        products = products.filter(category__slug=category_slug)

    categories = Category.objects.all()
    return render(
        request,
        "catalog/list.html",
        {
            "products": products,
            "categories": categories,
            "q": q,
            "selected_category": category_slug,
            "result_count": products.count(),
        },
    )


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
    return render(
        request,
        "catalog/detail.html",
        {
            "product": product,
            "related": related,
        },
    )


@login_required
def request_lot(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    if request.method != "POST":
        return redirect("catalog-detail", slug=slug)

    if product.stock < 1:
        messages.error(request, "Цей лот зараз недоступний.")
        return redirect("catalog-detail", slug=slug)

    order = Order.objects.create(
        user=request.user,
        status=Order.Status.PENDING,
        note=f"Заявка з вітрини: {product.slug}",
        total=product.price,
    )
    OrderItem.objects.create(
        order=order,
        product=product,
        quantity=1,
        unit_price=product.price,
    )
    messages.success(
        request,
        f"Заявку на «{product.name}» прийнято. Дивіться у кабінеті.",
    )
    return redirect("account")
