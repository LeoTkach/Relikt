import logging
import time

from django.db import OperationalError
from django.utils.deprecation import MiddlewareMixin

from .models import RequestLog

logger = logging.getLogger("accounts.request")

SKIP_PREFIXES = (
    "/static/",
    "/media/",
    "/favicon.ico",
    "/__debug__/",
)


class RequestLogMiddleware(MiddlewareMixin):
    """Persist notable HTTP requests for monitoring (skip static assets)."""

    def process_request(self, request):
        request._relikt_start = time.perf_counter()

    def process_response(self, request, response):
        path = request.path or ""
        if any(path.startswith(p) for p in SKIP_PREFIXES):
            return response

        started = getattr(request, "_relikt_start", None)
        duration_ms = int((time.perf_counter() - started) * 1000) if started else 0
        user = request.user if getattr(request, "user", None) and request.user.is_authenticated else None
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
        ua = (request.META.get("HTTP_USER_AGENT") or "")[:512]

        try:
            RequestLog.objects.create(
                path=path[:512],
                method=request.method[:10],
                status_code=int(response.status_code),
                duration_ms=max(duration_ms, 0),
                user=user,
                ip_address=ip or None,
                user_agent=ua,
            )
        except OperationalError:
            # Migrations not ready yet
            pass
        except Exception:
            logger.exception("request log failed for %s %s", request.method, path)

        if response.status_code >= 500:
            logger.error(
                "request method=%s path=%s status=%s duration_ms=%s user=%s",
                request.method,
                path,
                response.status_code,
                duration_ms,
                getattr(user, "username", "-"),
            )
        elif response.status_code >= 400:
            logger.warning(
                "request method=%s path=%s status=%s duration_ms=%s",
                request.method,
                path,
                response.status_code,
                duration_ms,
            )
        else:
            logger.info(
                "request method=%s path=%s status=%s duration_ms=%s",
                request.method,
                path,
                response.status_code,
                duration_ms,
            )
        return response
