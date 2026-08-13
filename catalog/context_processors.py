from django.db import OperationalError, ProgrammingError


def site_settings(request):
    try:
        from .models import SiteSettings

        return {"site": SiteSettings.load()}
    except (OperationalError, ProgrammingError):
        return {"site": None}
