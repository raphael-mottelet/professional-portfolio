from django.contrib import admin
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from django.conf import settings
from django.http import HttpResponseForbidden
from django.utils.html import format_html

from .models import Education, Experience, Project, ProjectImage, SocialLink, Presentation, PresentationPhoto, Technology, Translation
from .translation import memory

class CustomAdminSite(admin.AdminSite):
    site_header = "Admin mottelet.dev"
    site_title = "Administration mottelet.dev"
    index_title = "Modèles de données"
    name = "APN application"
    enable_nav_sidebar = True



class PresentationPhotoInline(admin.StackedInline):
    """Ajouter, ordonner ou retirer les photos directement dans la présentation."""
    model = PresentationPhoto
    extra = 0
    max_num = 3

    def get_formset(self, request, obj=None, **kwargs):
        # Refuse aussi côté serveur plus de trois photos.
        return super().get_formset(request, obj, validate_max=True, **kwargs)


class PresentationAdmin(admin.ModelAdmin):
    inlines = [PresentationPhotoInline]


class ProjectImageInline(admin.TabularInline):
    """Diagrammes, architecture, aperçus... directement dans la fiche du projet."""
    model = ProjectImage
    extra = 1
    fields = ['preview', 'image', 'kind', 'caption', 'order']
    readonly_fields = ['preview']

    @admin.display(description='aperçu')
    def preview(self, item):
        return format_html('<img src="{}" alt="" style="max-width: 120px; max-height: 80px">', item.image.url) if item.image else ''


class ProjectAdmin(admin.ModelAdmin):
    fields = ['name', 'imageSrc', 'description', 'details', 'techs', 'technologies', 'github']
    autocomplete_fields = ['technologies']
    inlines = [ProjectImageInline]
    search_fields = ['name', 'techs']

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        # Le champ de saisie rapide a changé : il décide, avec les étiquettes qui viennent d'être ajoutées.
        if 'techs' in form.changed_data:
            before = set(form.initial.get('technologies') or [])
            form.instance.set_technologies_from_text([t for t in form.cleaned_data['technologies'] if t not in before])
        else:
            form.instance.set_text_from_technologies()


@admin.register(Technology)
class TechnologyAdmin(admin.ModelAdmin):
    list_display = ['name', 'order']
    list_editable = ['order']
    search_fields = ['name']


# Register other models
admin.site.register(Education)
admin.site.register(Experience)
admin.site.register(Project, ProjectAdmin)
admin.site.register(SocialLink)
admin.site.register(Presentation, PresentationAdmin)


@admin.register(Translation)
class TranslationAdmin(admin.ModelAdmin):
    """Corriger une traduction : elle n'est ensuite plus remplacée automatiquement."""
    list_display = ['__str__', 'french', 'english', 'status']
    list_filter = ['status']
    search_fields = ['source', 'french', 'english']
    readonly_fields = ['source', 'status']
    fields = ['source', 'french', 'english', 'status']
    actions = ['translate_again']

    def has_add_permission(self, request):
        return False

    def save_model(self, request, obj, form, change):
        if form.changed_data:
            obj.status = Translation.MANUAL
        super().save_model(request, obj, form, change)

    @admin.action(description='Refaire la traduction automatique')
    def translate_again(self, request, queryset):
        for translation in queryset:
            memory.update(translation)
