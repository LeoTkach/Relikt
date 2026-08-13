"""Helpers for purchase-gated features (reviews, etc.)."""

from orders.models import Order, OrderItem


def user_has_purchased(user, product) -> bool:
    if not getattr(user, "is_authenticated", False):
        return False
    return (
        OrderItem.objects.filter(order__user=user, product=product)
        .exclude(order__status=Order.Status.CANCELLED)
        .exists()
    )
