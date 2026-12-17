import re
from datetime import timedelta
from urllib.parse import urlsplit

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from . import captcha
from .models import BlockedAddress, TrafficEvent
from .network import get_client_ip, is_search_engine
from .traffic import record, record_robot


class PublicView(APIView):
    """Appelée par les visiteurs, sans compte ni cookie."""
    authentication_classes = []
    permission_classes = [AllowAny]


class CaptchaThrottle(AnonRateThrottle):
    scope = 'captcha'


class VisitThrottle(AnonRateThrottle):
    scope = 'visits'


class ChallengeView(PublicView):
    throttle_classes = [CaptchaThrottle]

    def get(self, request):
        return Response(captcha.create_challenge(get_client_ip(request), request.META.get('HTTP_USER_AGENT', '')))


class VerifyView(PublicView):
    throttle_classes = [CaptchaThrottle]

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        ip, user_agent = get_client_ip(request), request.META.get('HTTP_USER_AGENT', '')
        token = captcha.verify(data, ip, user_agent)
        if token is None:
            record_robot(ip, user_agent, request.path, 'Captcha échoué')
            return Response({'detail': 'Captcha refusé.', 'code': 'captcha'}, status=400)
        # Une personne piégée par erreur se débloque elle-même.
        BlockedAddress.objects.filter(ip=ip, automatic=True).delete()
        # Et son compteur de requêtes repart de zéro.
        cache.delete(f'content:{ip}')
        return Response({'pass': token})


class VisitView(PublicView):
    """Pages vues et clics envoyés par le site."""
    throttle_classes = [VisitThrottle]

    def post(self, request):
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        events = request.data.get('events') if isinstance(request.data, dict) else None
        if not isinstance(events, list) or len(events) > 20:
            return Response({'detail': 'Données invalides.'}, status=400)
        if is_search_engine(user_agent):
            return Response(status=204)
        ip = get_client_ip(request)
        if request.data.get('automated'):
            record_robot(ip, user_agent, '/', 'Navigateur piloté')
            return Response(status=204)
        for event in events:
            if not isinstance(event, dict) or event.get('kind') not in (TrafficEvent.VIEW, TrafficEvent.CLICK):
                return Response({'detail': 'Données invalides.'}, status=400)
        for event in events:
            path = self.clean(event.get('path'), 200)
            record(
                event['kind'], ip, user_agent, path if path.startswith('/') else '/',
                category=self.clean(event.get('category'), 40), element=self.clean(event.get('element'), 120),
                # Seulement le nom du site d'où vient le visiteur, pas l'adresse complète de la page.
                referrer=(urlsplit(self.clean(event.get('referrer'), 500)).hostname or '')[:120])
        return Response(status=204)

    @staticmethod
    def clean(value, length):
        return re.sub(r'[\x00-\x1f\s]+', ' ', value).strip()[:length] if isinstance(value, str) else ''


def trap(request):
    """Lien invisible sur le site et interdit par robots.txt : seul un robot qui suit tout arrive ici."""
    ip, user_agent = get_client_ip(request), request.META.get('HTTP_USER_AGENT', '')
    if settings.ANTIBOT_ENABLED and not is_search_engine(user_agent):
        BlockedAddress.objects.get_or_create(
            ip=ip, defaults={'automatic': True, 'reason': 'Lien piège suivi', 'until': timezone.now() + timedelta(days=1)})
        record_robot(ip, user_agent, request.path, 'Lien piège suivi')
    return HttpResponse(status=204)


def robots(request):
    """Les moteurs de recherche ont besoin du contenu pour afficher le site ; le reste ne les regarde pas."""
    return HttpResponse('User-agent: *\nDisallow: /trap/\nDisallow: /admin/\nDisallow: /agent/\n', content_type='text/plain')
