from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.db.models.signals import post_save
from django.dispatch import receiver

from .audit import log_audit
from .models import AuditEvent, UserProfile

User = get_user_model()


@receiver(post_save, sender=User)
def ensure_profile(sender, instance, created, **kwargs):
    role = UserProfile.Role.STAFF if instance.is_staff else UserProfile.Role.BUYER
    profile, profile_created = UserProfile.objects.get_or_create(
        user=instance,
        defaults={
            "display_name": instance.get_full_name() or instance.username,
            "role": role,
            "email_confirmed": bool(instance.email) and instance.is_staff,
        },
    )
    if not profile_created:
        desired = UserProfile.Role.STAFF if instance.is_staff else profile.role
        if instance.is_staff and profile.role != UserProfile.Role.STAFF:
            profile.role = UserProfile.Role.STAFF
            profile.save(update_fields=["role", "updated_at"])
        elif desired != profile.role and instance.is_staff:
            profile.role = desired
            profile.save(update_fields=["role", "updated_at"])


@receiver(user_logged_in)
def audit_login(sender, request, user, **kwargs):
    log_audit(
        AuditEvent.Action.LOGIN,
        user=user,
        request=request,
        message=f"Вхід: {user.username}",
    )


@receiver(user_logged_out)
def audit_logout(sender, request, user, **kwargs):
    log_audit(
        AuditEvent.Action.LOGOUT,
        user=user,
        request=request,
        message=f"Вихід: {getattr(user, 'username', 'anon')}",
    )
