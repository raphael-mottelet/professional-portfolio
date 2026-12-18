from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from visitors_app.captcha import has_pass
from visitors_app.network import get_client_ip
from visitors_app.views import PublicView

from . import guard
from .service import answer


class MinuteThrottle(AnonRateThrottle):
    scope = 'agent-minute'


class DayThrottle(AnonRateThrottle):
    scope = 'agent-day'


class HasCaptchaPass(BasePermission):
    """Vérifié avant les limites : un captcha demandé ne compte pas comme une question."""

    def has_permission(self, request, view):
        if not has_pass(request, get_client_ip(request)):
            raise PermissionDenied({'detail': 'Captcha requis.', 'code': 'captcha'})
        return True


class AskView(PublicView):
    """Une question, une réponse. Le site n'envoie que des questions : impossible de faire passer un faux message de l'agent."""
    permission_classes = [HasCaptchaPass]
    throttle_classes = [MinuteThrottle, DayThrottle]

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        question = data.get('question')
        if not isinstance(question, str):
            return Response({'detail': 'Question invalide.'}, status=400)
        question = guard.clean(question)
        if not question or len(question) > guard.MAX_QUESTION:
            return Response({'detail': f'Question vide ou de plus de {guard.MAX_QUESTION} caractères.'}, status=400)
        language = 'en' if data.get('language') == 'en' else 'fr'
        texts = answer(question, language, request.META['HTTP_X_CAPTCHA_PASS'], get_client_ip(request))
        return Response({'answer': texts[language], 'translations': texts})
