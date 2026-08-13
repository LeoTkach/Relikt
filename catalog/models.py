from django.conf import settings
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

    class Condition(models.TextChoices):
        EXCELLENT = "excellent", "Відмінний"
        GOOD = "good", "Добрий"
        FAIR = "fair", "Задовільний"
        PARTS = "parts", "Під відновлення"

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
    movement = models.CharField("механізм", max_length=160, blank=True)
    case_size_mm = models.PositiveSmallIntegerField("діаметр корпусу, мм", null=True, blank=True)
    reference = models.CharField("референс", max_length=120, blank=True, db_index=True)
    condition = models.CharField(
        "стан",
        max_length=20,
        choices=Condition.choices,
        default=Condition.GOOD,
        db_index=True,
    )
    image = models.ImageField("фото", upload_to="products/", blank=True)
    price = models.DecimalField("ціна", max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField("залишок", default=1)
    is_active = models.BooleanField("активний", default=True, db_index=True)
    is_featured = models.BooleanField("на вітрині", default=False, db_index=True)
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
            models.Index(fields=["is_featured", "is_active"], name="prod_featured_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(price__gte=0),
                name="product_price_non_negative",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.brand} — {self.name}"


class WishlistItem(models.Model):
    """Збережений лот у обраному користувача."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wishlist_items",
        verbose_name="користувач",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="wishlisted_by",
        verbose_name="товар",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "обране"
        verbose_name_plural = "обране"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"],
                name="unique_wishlist_user_product",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "-created_at"], name="wish_user_created_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.user} ♥ {self.product}"


class SiteSettings(models.Model):
    """Singleton: тексти лендінгу, CTA, контакти, футер."""

    tagline = models.CharField("слоган у хедері", max_length=160, blank=True)
    hero_kicker = models.CharField("hero eyebrow", max_length=120, blank=True)
    hero_title = models.CharField("hero заголовок", max_length=200, blank=True)
    hero_lead = models.TextField("hero підзаголовок", blank=True)
    hero_cta_primary = models.CharField("hero CTA основна", max_length=80, blank=True)
    hero_cta_secondary = models.CharField("hero CTA другорядна", max_length=80, blank=True)

    atelier_kicker = models.CharField("ательє eyebrow", max_length=120, blank=True)
    atelier_title = models.CharField("ательє заголовок", max_length=200, blank=True)
    atelier_body = models.TextField("ательє текст", blank=True)

    featured_title = models.CharField("вибрані — заголовок", max_length=160, blank=True)
    featured_lead = models.CharField("вибрані — підзаголовок", max_length=255, blank=True)
    categories_title = models.CharField("категорії — заголовок", max_length=160, blank=True)
    categories_lead = models.CharField("категорії — підзаголовок", max_length=255, blank=True)

    cta_title = models.CharField("CTA заголовок", max_length=200, blank=True)
    cta_body = models.TextField("CTA текст", blank=True)
    cta_primary = models.CharField("CTA кнопка 1", max_length=80, blank=True)
    cta_secondary = models.CharField("CTA кнопка 2", max_length=80, blank=True)

    footer_blurb = models.TextField("футер опис", blank=True)
    contact_email = models.EmailField("email", blank=True)
    contact_phone = models.CharField("телефон", max_length=40, blank=True)
    contact_address = models.CharField("адреса", max_length=255, blank=True)
    contact_hours = models.CharField("години роботи", max_length=120, blank=True)
    demo_note = models.CharField("демо-нотатка", max_length=160, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "налаштування сайту"
        verbose_name_plural = "налаштування сайту"

    def __str__(self) -> str:
        return "Relikt site settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class AtelierService(models.Model):
    """Послуга / пункт майстерні на лендінгу."""

    title = models.CharField("назва", max_length=160)
    description = models.TextField("опис", blank=True)
    sort_order = models.PositiveSmallIntegerField("порядок", default=0, db_index=True)
    is_active = models.BooleanField("активна", default=True, db_index=True)

    class Meta:
        verbose_name = "послуга ательє"
        verbose_name_plural = "послуги ательє"
        ordering = ["sort_order", "id"]

    def __str__(self) -> str:
        return self.title


class Testimonial(models.Model):
    """Відгук клієнта на лендінгу."""

    author_name = models.CharField("автор", max_length=120)
    author_role = models.CharField("роль / місто", max_length=160, blank=True)
    text = models.TextField("текст")
    rating = models.PositiveSmallIntegerField("оцінка", default=5)
    sort_order = models.PositiveSmallIntegerField("порядок", default=0, db_index=True)
    is_active = models.BooleanField("активний", default=True, db_index=True)

    class Meta:
        verbose_name = "відгук на вітрині"
        verbose_name_plural = "відгуки на вітрині"
        ordering = ["sort_order", "id"]

    def __str__(self) -> str:
        return f"{self.author_name} ({self.rating}/5)"


class FAQItem(models.Model):
    """Питання-відповідь."""

    question = models.CharField("питання", max_length=255)
    answer = models.TextField("відповідь")
    sort_order = models.PositiveSmallIntegerField("порядок", default=0, db_index=True)
    is_active = models.BooleanField("активне", default=True, db_index=True)

    class Meta:
        verbose_name = "FAQ"
        verbose_name_plural = "FAQ"
        ordering = ["sort_order", "id"]

    def __str__(self) -> str:
        return self.question
