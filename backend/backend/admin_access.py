import re

from django.conf import settings
from django.http import HttpResponseNotFound

ADMIN = re.compile(r'^/admin(/|$)')


class AdminHostMiddleware:
    """Seconde barrière derrière nginx : hors de ADMIN_HOST, /admin n'existe pas."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if settings.ADMIN_HOST and ADMIN.match(request.path) and request.get_host().split(':')[0].lower() != settings.ADMIN_HOST:
            return HttpResponseNotFound()
        return self.get_response(request)
