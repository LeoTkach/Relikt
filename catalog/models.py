from django.db import models


class Category(models.Model):
    """Епоха / тип годинників (механіка, кварц, кишенькові…)."""

    name = models.CharField("назва", max_length=120, unique=True)
    slug = models.SlugField("slug", max_length=140, unique=True)
    description = models.TextField("опис", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "категорія"
        verbose_name_plural = "категорії"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["slug"], name="cat_slug_idx"),
            models.Index(fields=["name"], name="cat_name_idx"),
        ]

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """Лот вінтажного годинника."""

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="категорія",
    )
    name = models.CharField("назва", max_length=200)
    slug = models.SlugField("slug", max_length=220, unique=True)
    brand = models.CharField("бренд", max_length=120, db_index=True)
    year = models.PositiveSmallIntegerField("рік", null=True, blank=True)
    description = models.TextField("опис", blank=True)
    price = models.DecimalField("ціна", max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField("залишок", default=1)
    is_active = models.BooleanField("активний", default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "товар"
        verbose_name_plural = "товари"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category", "is_active"], name="prod_cat_active_idx"),
            models.Index(fields=["price"], name="prod_price_idx"),
            models.Index(fields=["slug"], name="prod_slug_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(price__gte=0),
                name="product_price_non_negative",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.brand} — {self.name}"
