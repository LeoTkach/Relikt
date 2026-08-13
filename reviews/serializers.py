from rest_framework import serializers

from catalog.purchases import user_has_purchased

from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    verified_purchase = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = (
            "id",
            "product",
            "product_name",
            "user",
            "username",
            "rating",
            "text",
            "verified_purchase",
            "created_at",
        )
        read_only_fields = ("id", "user", "created_at", "verified_purchase")

    def get_verified_purchase(self, obj):
        return user_has_purchased(obj.user, obj.product)

    def validate(self, attrs):
        request = self.context["request"]
        product = attrs.get("product") or getattr(self.instance, "product", None)
        if product is None:
            raise serializers.ValidationError("Потрібно вказати товар.")
        if not user_has_purchased(request.user, product):
            raise serializers.ValidationError(
                "Відгук можна залишити лише після покупки цього лоту."
            )
        if self.instance is None and Review.objects.filter(
            user=request.user, product=product
        ).exists():
            raise serializers.ValidationError(
                "Ви вже залишили відгук на цей лот. Можна лише оновити існуючий."
            )
        return attrs
