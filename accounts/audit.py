import logging

from .models import AuditEvent

logger = logging.getLogger("accounts.audit")


def client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit(
    action,
    *,
    user=None,
    request=None,
    object_type="",
    object_id="",
    message="",
    metadata=None,
):
    try:
        event = AuditEvent.objects.create(
            action=action,
            user=user if getattr(user, "is_authenticated", False) else None,
            object_type=object_type or "",
            object_id=str(object_id) if object_id not in (None, "") else "",
            message=message or "",
            ip_address=client_ip(request),
            metadata=metadata or {},
        )
        logger.info(
            "audit action=%s user=%s object=%s:%s msg=%s",
            action,
            getattr(user, "username", None),
            object_type,
            object_id,
            message,
        )
        return event
    except Exception:
        logger.exception("Failed to write audit event %s", action)
        return None
