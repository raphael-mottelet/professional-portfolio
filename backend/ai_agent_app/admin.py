from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone

from visitors_app import geo
from visitors_app.purge import purge_view

from .models import AgentContext, AgentConversation, AgentQuestion, AgentSettings

PARIS = ZoneInfo('Europe/Paris')
PERIODS = [(1, "Aujourd'hui"), (7, '7 jours'), (30, '30 jours'), (90, '90 jours')]
# Questions affichées au plus sur la page des conversations.
CONVERSATION_LIMIT = 500


@admin.register(AgentContext)
class AgentContextAdmin(admin.ModelAdmin):
    list_display = ['title', 'is_active', 'order', 'updated']
    list_editable = ['is_active', 'order']
    search_fields = ['title', 'content', 'keywords']


@admin.register(AgentSettings)
class AgentSettingsAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'enabled', 'use_site_content', 'question_retention_days']

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not AgentSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AgentQuestion)
class AgentQuestionAdmin(admin.ModelAdmin):
    """Les questions refusées montrent ce qui manque au contexte, ou ce que les visiteurs tentent."""
    list_display = ['created', 'ip', 'question', 'outcome', 'reason', 'language']
    list_filter = ['outcome', 'language', 'created']
    search_fields = ['question', 'answer', 'ip']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(AgentConversation)
class AgentConversationAdmin(admin.ModelAdmin):
    """Page de lecture : chaque adresse IP, avec ses questions et les réponses de l'agent dans l'ordre."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @staticmethod
    def get_days(data):
        try:
            days = int(data.get('jours', 7))
        except ValueError:
            days = 7
        return days if days in dict(PERIODS) else 7

    def get_urls(self):
        return [path('purger/', self.admin_site.admin_view(self.purge_questions_view), name='ai_agent_app_purge_questions')] + super().get_urls()

    def purge_questions_view(self, request):
        return purge_view(self, request, AgentQuestion.objects.all(), 'ai_agent_app.delete_agentquestion', "les conversations avec l'agent",
                          reverse('admin:ai_agent_app_agentconversation_changelist'))

    def changelist_view(self, request, extra_context=None):
        if not self.has_view_permission(request):
            raise PermissionDenied
        days = self.get_days(request.GET)
        first = timezone.now().astimezone(PARIS).date() - timedelta(days=days - 1)
        questions = list(AgentQuestion.objects.filter(created__gte=datetime.combine(first, time.min, PARIS))[:CONVERSATION_LIMIT])
        groups = {}
        # Du plus récent au plus ancien : la conversation la plus récente vient en premier.
        for question in questions:
            group = groups.setdefault(question.ip, {'ip': question.ip, 'last': question.created, 'questions': []})
            group['questions'].append(question)
        for group in groups.values():
            group['place'] = geo.describe(geo.locate(group['ip'])) if group['ip'] else ''
            # Chaque conversation se lit dans l'ordre où elle a eu lieu.
            group['questions'].reverse()
            group['refused'] = sum(q.outcome == AgentQuestion.REFUSED for q in group['questions'])
        return TemplateResponse(request, 'admin/ai_agent_app/conversations.html', {
            **self.admin_site.each_context(request),
            'title': 'Conversations par adresse IP',
            'opts': self.model._meta,
            'periods': PERIODS,
            'days': days,
            'groups': list(groups.values()),
            'total': len(questions),
            'full': len(questions) == CONVERSATION_LIMIT,
            'limit': CONVERSATION_LIMIT,
            'retention': AgentSettings.load().question_retention_days,
            'paris': PARIS,
            'can_purge': request.user.has_perm('ai_agent_app.delete_agentquestion'),
        })
