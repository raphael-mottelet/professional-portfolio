from django.contrib import admin

from .models import AgentContext, AgentQuestion, AgentSettings


@admin.register(AgentContext)
class AgentContextAdmin(admin.ModelAdmin):
    list_display = ['title', 'is_active', 'order', 'updated']
    list_editable = ['is_active', 'order']
    search_fields = ['title', 'content', 'keywords']


@admin.register(AgentSettings)
class AgentSettingsAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'enabled', 'use_site_content']

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not AgentSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AgentQuestion)
class AgentQuestionAdmin(admin.ModelAdmin):
    """Les questions refusées montrent ce qui manque au contexte, ou ce que les visiteurs tentent."""
    list_display = ['created', 'question', 'outcome', 'reason', 'language']
    list_filter = ['outcome', 'language', 'created']
    search_fields = ['question', 'answer']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
