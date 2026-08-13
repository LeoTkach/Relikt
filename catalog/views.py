from django.shortcuts import get_object_or_404, render
from rest_framework import viewsets

from accounts.permissions import IsStaffOrReadOnly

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
        active = self.request.query_params.get("active")
        if active in ("1", "true", "True"):
            qs = qs.filter(is_active=True)
        return qs


def catalog_list(request):
    products = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related("reviews")
        .order_by("brand", "name")
    )
    categories = Category.objects.all()
    return render(
        request,
        "catalog/list.html",
        {"products": products, "categories": categories, "brand": "Relikt"},
    )


def catalog_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related(
            "reviews__user",
        ),
        slug=slug,
        is_active=True,
    )
    return render(
        request,
        "catalog/detail.html",
        {"product": product, "brand": "Relikt"},
    )
