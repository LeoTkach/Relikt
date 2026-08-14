from django.conf import settings
from django.db import models

from catalog.models import Product


class Order(models.Model):
    """Замовлення покупця."""

    class Status(models.TextChoices):
        PENDING = "pending", "Очікує"
        PAID = "paid", "Оплачено"
        SHIPPED = "shipped", "Відправлено"
        CANCELLED = "cancelled", "Скасовано"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
        verbose_name="покупець",
    )
    status = models.CharField(
        "статус",
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    total = models.DecimalField("сума", max_digits=12, decimal_places=2, default=0)
    note = models.CharField("нотатка", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "замовлення"
        verbose_name_plural = "замовлення"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"], name="order_user_status_idx"),
            models.Index(fields=["-created_at"], name="order_created_idx"),
        ]

    def __str__(self) -> str:
        return f"Order #{self.pk} ({self.user})"


class OrderItem(models.Model):
    """Позиція замовлення (M2M Product ↔ Order)."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="замовлення",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name="товар",
    )
    quantity = models.PositiveIntegerField("кількість", default=1)
    unit_price = models.DecimalField("ціна за од.", max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = "позиція замовлення"
        verbose_name_plural = "позиції замовлення"
        constraints = [
            models.UniqueConstraint(
                fields=["order", "product"],
                name="unique_product_per_order",
            ),
            models.CheckConstraint(
                check=models.Q(quantity__gte=1),
                name="orderitem_quantity_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["order"], name="orderitem_order_idx"),
            models.Index(fields=["product"], name="orderitem_product_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.product} × {self.quantity}"

    @property
    def line_total(self):
        return self.unit_price * self.quantity
