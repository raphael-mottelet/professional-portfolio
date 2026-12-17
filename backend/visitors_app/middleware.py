import re

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse

from .captcha import has_pass
from .models import BlockedAddress
from .network import get_client_ip, is_robot
from .traffic import record_robot

CONTENT = re.compile(r'^/get_')
PROTECTED = re.compile(r'^/(get_|agent/|captcha/|visits/)')


class AntiBotMiddleware:
    """Réserve l'API aux navigateurs qui affichent le site. L'administrateur connecté n'est pas concerné."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if settings.ANTIBOT_ENABLED and PROTECTED.match(request.path):
            code = self.refuse(request)
            if code:
                return JsonResponse({'detail': 'Accès refusé.', 'code': code}, status=403)
        return self.get_response(request)

    def refuse(self, request):
        """Code du refus, ou None. « captcha » : le visiteur peut se débloquer en réussissant le captcha."""
        if request.user.is_authenticated and request.user.is_superuser:
            return None
        ip = get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')

        blocked = BlockedAddress.active(ip)
        if blocked and not blocked.automatic:
            return 'blocked'
        if is_robot(user_agent):
            record_robot(ip, user_agent, request.path, 'Outil automatisé')
            return 'robot'
        # Le navigateur ajoute toujours l'origine quand le site appelle l'API.
        if request.META.get('HTTP_ORIGIN') not in settings.CORS_ALLOWED_ORIGINS:
            record_robot(ip, user_agent, request.path, "Appel direct de l'API")
            return 'robot'
        if not CONTENT.match(request.path) and not request.path.startswith('/agent/'):
            return None
        if blocked and not has_pass(request, ip):
            return 'captcha'
        if CONTENT.match(request.path) and self.too_many(ip) and not has_pass(request, ip):
            record_robot(ip, user_agent, request.path, 'Trop de requêtes')
            return 'captcha'
        return None

    @staticmethod
    def too_many(ip):
        key = f'content:{ip}'
        if cache.add(key, 1, 60):
            return False
        try:
            return cache.incr(key) > settings.CONTENT_REQUESTS_PER_MINUTE
        except ValueError:
            # La minute vient de s'écouler.
            return False
