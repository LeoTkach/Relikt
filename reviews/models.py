from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from catalog.models import Product


class Review(models.Model):
    """Відгук покупця на товар."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="товар",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="автор",
    )
    rating = models.PositiveSmallIntegerField(
        "оцінка",
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    text = models.TextField("текст", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "відгук"
        verbose_name_plural = "відгуки"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "user"],
                name="unique_review_per_user_product",
            ),
        ]
        indexes = [
            models.Index(fields=["product", "-created_at"], name="review_prod_created_idx"),
            models.Index(fields=["rating"], name="review_rating_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.product}: {self.rating}/5 by {self.user}"
