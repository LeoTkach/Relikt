from rest_framework import serializers

from .models import Category, Product


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug", "description", "created_at")
        read_only_fields = ("id", "created_at")


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "category",
            "category_name",
            "name",
            "slug",
            "brand",
            "year",
            "description",
            "movement",
            "case_size_mm",
            "reference",
            "condition",
            "image",
            "price",
            "stock",
            "is_active",
            "is_featured",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")
