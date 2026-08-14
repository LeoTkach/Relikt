from decimal import Decimal

from rest_framework import serializers

from catalog.models import Product

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_brand = serializers.CharField(source="product.brand", read_only=True)

    class Meta:
        model = OrderItem
        fields = (
            "id",
            "product",
            "product_name",
            "product_brand",
            "quantity",
            "unit_price",
        )
        read_only_fields = ("id", "unit_price")


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "user",
            "username",
            "status",
            "total",
            "note",
            "items",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "total", "created_at", "updated_at")

    def create(self, validated_data):
        items_data = validated_data.pop("items")
        # ``perform_create`` already passes the caller through ``save(user=...)``;
        # only fall back to the request when the serializer is used directly.
        validated_data.setdefault("user", self.context["request"].user)
        order = Order.objects.create(**validated_data)
        total = Decimal("0")
        for item in items_data:
            product: Product = item["product"]
            quantity = item["quantity"]
            unit_price = product.price
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                unit_price=unit_price,
            )
            total += unit_price * quantity
        order.total = total
        order.save(update_fields=["total"])
        return order

    def update(self, instance, validated_data):
        items_data = validated_data.pop("items", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if items_data is not None:
            instance.items.all().delete()
            total = Decimal("0")
            for item in items_data:
                product: Product = item["product"]
                quantity = item["quantity"]
                unit_price = product.price
                OrderItem.objects.create(
                    order=instance,
                    product=product,
                    quantity=quantity,
                    unit_price=unit_price,
                )
                total += unit_price * quantity
            instance.total = total
        instance.save()
        return instance
