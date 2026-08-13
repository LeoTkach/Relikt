from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    class Role(models.TextChoices):
        BUYER = "buyer", "Покупець"
        STAFF = "staff", "Персонал"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="користувач",
    )
    display_name = models.CharField("відображуване імʼя", max_length=120, blank=True)
    phone = models.CharField("телефон", max_length=40, blank=True)
    city = models.CharField("місто", max_length=120, blank=True)
    delivery_notes = models.TextField("нотатки доставки", blank=True)
    accent_color = models.CharField(
        "колір ініціалів",
        max_length=7,
        default="#8a6a2e",
        help_text="HEX для аватара-ініціалів",
    )
    role = models.CharField(
        "роль",
        max_length=20,
        choices=Role.choices,
        default=Role.BUYER,
        db_index=True,
    )
    email_confirmed = models.BooleanField("email підтверджено", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "профіль"
        verbose_name_plural = "профілі"
        indexes = [
            models.Index(fields=["role"], name="profile_role_idx"),
        ]

    def __str__(self) -> str:
        return self.display_name or self.user.get_username()

    @property
    def initials(self) -> str:
        source = self.display_name or self.user.get_username()
        parts = [p for p in source.replace(".", " ").split() if p]
        if not parts:
            return "?"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[1][0]).upper()


class RequestLog(models.Model):
    """HTTP request monitoring record (ЛР4 logging/monitoring)."""

    path = models.CharField(max_length=512, db_index=True)
    method = models.CharField(max_length=10, db_index=True)
    status_code = models.PositiveSmallIntegerField(db_index=True)
    duration_ms = models.PositiveIntegerField(default=0, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="request_logs",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True, db_index=True)
    user_agent = models.CharField(max_length=512, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "лог запиту"
        verbose_name_plural = "логи запитів"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["-created_at", "status_code"], name="reqlog_created_status_idx"),
            models.Index(fields=["user", "-created_at"], name="reqlog_user_created_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.method} {self.path} → {self.status_code}"


class AuditEvent(models.Model):
    """Business-event audit trail."""

    class Action(models.TextChoices):
        LOGIN = "login", "Вхід"
        LOGOUT = "logout", "Вихід"
        REGISTER = "register", "Реєстрація"
        PASSWORD_RESET = "password_reset", "Скидання пароля"
        ORDER_PLACED = "order_placed", "Замовлення"
        REVIEW_CREATED = "review_created", "Відгук створено"
        REVIEW_UPDATED = "review_updated", "Відгук оновлено"
        WISHLIST_ADD = "wishlist_add", "Обране +"
        WISHLIST_REMOVE = "wishlist_remove", "Обране −"
        PROFILE_UPDATE = "profile_update", "Профіль"

    action = models.CharField(max_length=40, choices=Action.choices, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_events",
    )
    object_type = models.CharField(max_length=80, blank=True, db_index=True)
    object_id = models.CharField(max_length=64, blank=True)
    message = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "аудит-подія"
        verbose_name_plural = "аудит-події"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["action", "-created_at"], name="audit_action_created_idx"),
            models.Index(fields=["user", "-created_at"], name="audit_user_created_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.action} @ {self.created_at:%Y-%m-%d %H:%M}"
