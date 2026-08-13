from rest_framework.permissions import BasePermission

from catalog.purchases import user_has_purchased


class HasPurchasedProduct(BasePermission):
    """Create/update review only if the user bought the product."""

    message = "Відгук доступний лише після покупки лоту."

    def has_permission(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        if not request.user or not request.user.is_authenticated:
            return False
        if view.action in ("update", "partial_update", "destroy"):
            return True
        product = request.data.get("product")
        if not product:
            return True
        from catalog.models import Product

        try:
            product_obj = Product.objects.get(pk=product)
        except (Product.DoesNotExist, ValueError, TypeError):
            return True
        return user_has_purchased(request.user, product_obj)

    def has_object_permission(self, request, view, obj):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        if request.user and request.user.is_staff:
            return True
        if obj.user != request.user:
            return False
        return user_has_purchased(request.user, obj.product)
