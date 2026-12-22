import re

from django import forms
from django.contrib import admin
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from django.conf import settings
from django.db.models import Max
from django.http import HttpResponseForbidden
from django.utils.html import format_html

from .models import Education, Experience, Project, ProjectImage, SocialLink, Presentation, PresentationPhoto, SiteColors, Technology, Translation
from .translation import memory
from .validators import validate_photo_size

class CustomAdminSite(admin.AdminSite):
    site_header = "Admin mottelet.dev"
    site_title = "Administration mottelet.dev"
    index_title = "Modèles de données"
    name = "APN application"
    enable_nav_sidebar = True



MAX_PHOTOS = 3


class SeveralFilesInput(forms.FileInput):
    allow_multiple_selected = True


class SeveralPhotosField(forms.ImageField):
    """Un champ, plusieurs photos : chacune passe les contrôles habituels."""
    widget = SeveralFilesInput

    def clean(self, data, initial=None):
        files = [file for file in (data if isinstance(data, (list, tuple)) else [data]) if file]
        return [super(SeveralPhotosField, self).clean(file, initial) for file in files]


class PresentationForm(forms.ModelForm):
    new_photos = SeveralPhotosField(
        label="ajouter des photos au fond d'écran animé", required=False, validators=[validate_photo_size],
        help_text=f"{MAX_PHOTOS} photos au total. Sélectionnez-les ensemble (Ctrl + clic). JPG, PNG ou WebP, 25 Mo maximum chacune, de préférence en paysage et larges de 1920 pixels ou plus. Leur ordre et leur cadrage se règlent en bas de page, une fois enregistrées.")
    new_watermark = forms.BooleanField(label='filigrane sur ces photos', required=False, initial=True, help_text="Écrit votre nom sur les photos dès l'envoi.")

    class Meta:
        model = Presentation
        fields = '__all__'

    def clean_new_photos(self):
        files = self.cleaned_data['new_photos']
        kept = 0
        if self.instance.pk:
            # Les photos cochées « supprimer » dans le même envoi libèrent leur place.
            removed = {self.data.get(key.replace('-DELETE', '-id')) for key in self.data if re.fullmatch(r'photos-\d+-DELETE', key)}
            kept = sum(str(pk) not in removed for pk in self.instance.photos.values_list('pk', flat=True))
        if files and kept + len(files) > MAX_PHOTOS:
            raise forms.ValidationError(f'{MAX_PHOTOS} photos au maximum : il y en a déjà {kept}, et vous en ajoutez {len(files)}. Supprimez-en en bas de page.')
        return files


class PresentationPhotoInline(admin.TabularInline):
    """Photos déjà envoyées : les ordonner, les cadrer, les retirer. Les nouvelles passent par le champ unique du formulaire."""
    model = PresentationPhoto
    fields = ['preview', 'framing', 'watermark', 'order']
    readonly_fields = ['preview']
    extra = 0

    def has_add_permission(self, request, obj=None):
        return False

    @admin.display(description='photo')
    def preview(self, item):
        return format_html('<img src="{}" alt="" style="max-width: 220px; max-height: 130px">', item.image.url)


class PresentationAdmin(admin.ModelAdmin):
    form = PresentationForm
    inlines = [PresentationPhotoInline]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        photos = form.instance.photos
        order = (photos.aggregate(last=Max('order'))['last'] or 0) + 1
        for i, file in enumerate(form.cleaned_data['new_photos']):
            photos.create(image=file, order=order + i, watermark=form.cleaned_data['new_watermark'])


class ProjectImageInline(admin.TabularInline):
    """Diagrammes, architecture, aperçus... directement dans la fiche du projet."""
    model = ProjectImage
    extra = 1
    fields = ['preview', 'image', 'kind', 'caption', 'watermark', 'order']
    readonly_fields = ['preview']

    @admin.display(description='aperçu')
    def preview(self, item):
        return format_html('<img src="{}" alt="" style="max-width: 120px; max-height: 80px">', item.image.url) if item.image else ''


class ProjectAdmin(admin.ModelAdmin):
    fields = ['name', 'imageSrc', 'description', 'details', 'techs', 'technologies', 'github', ('deployed', 'git_repo', 'personal', 'company')]
    list_display = ['name', 'deployed', 'git_repo', 'personal', 'company']
    list_editable = ['deployed', 'git_repo', 'personal', 'company']
    list_filter = ['deployed', 'git_repo', 'personal', 'company']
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


@admin.register(SiteColors)
class SiteColorsAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'experience', 'formation', 'projets', 'social', 'project_page']

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not SiteColors.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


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
