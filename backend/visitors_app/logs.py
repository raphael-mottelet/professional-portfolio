"""Nettoyage des journaux : chaque ligne de plus de trois mois est effacée, les plus récentes restent."""
import logging
from datetime import timedelta

from axes.models import AccessAttempt, AccessFailureLog, AccessLog
from django.conf import settings
from django.contrib.admin.models import LogEntry
from django.core.cache import cache
from django.utils import timezone

from ai_agent_app.models import AgentQuestion, AgentSettings

from .models import BlockedAddress, TrafficEvent

logger = logging.getLogger(__name__)

# (journal, champ qui contient sa date)
LOGS = [
    (TrafficEvent, 'created'),
    (AgentQuestion, 'created'),
    (AccessLog, 'attempt_time'),
    (AccessAttempt, 'attempt_time'),
    (AccessFailureLog, 'attempt_time'),
    (LogEntry, 'action_time'),
]


def purge_logs():
    """Nombre de lignes effacées dans chaque journal."""
    limit = timezone.now() - timedelta(days=settings.LOG_RETENTION_DAYS)
    deleted = {str(model._meta.verbose_name_plural): model.objects.filter(**{f'{field}__lt': limit}).delete()[0] for model, field in LOGS}
    # Les questions à l'agent peuvent être gardées moins longtemps (réglages de l'agent, dans l'administration).
    days = AgentSettings.load().question_retention_days
    if days < settings.LOG_RETENTION_DAYS:
        name = str(AgentQuestion._meta.verbose_name_plural)
        deleted[name] += AgentQuestion.objects.filter(created__lt=timezone.now() - timedelta(days=days)).delete()[0]
    # Les blocages temporaires terminés ne servent plus ; les blocages manuels restent.
    BlockedAddress.objects.filter(until__lt=timezone.now()).delete()
    return deleted


class DailyPurgeMiddleware:
    """Lance le nettoyage une fois par jour. La vérification de santé de Docker suffit à le déclencher, même sans visiteur."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if cache.add('logs-purged', True, 86400):
            try:
                total = sum(purge_logs().values())
                if total:
                    logger.info('Journaux : %s ligne(s) de plus de %s jours effacée(s)', total, settings.LOG_RETENTION_DAYS)
            except Exception:
                # Un nettoyage raté ne doit pas empêcher le site de répondre : nouvel essai dans une heure.
                logger.exception('Nettoyage des journaux impossible')
                cache.set('logs-purged', True, 3600)
        return response
