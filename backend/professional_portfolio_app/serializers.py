from rest_framework import serializers
from .models import Experience, Education, Project, SocialLink, Presentation, PresentationPhoto, ProjectImage, Translation
from .translation import memory

class TranslatedSerializer(serializers.ModelSerializer):
    """Ajoute les versions française et anglaise des textes : {"fr": {"title": ...}, "en": {"title": ...}}."""
    translations = serializers.SerializerMethodField()

    def get_translations(self, item):
        # Une seule lecture de la table, même pour une liste.
        if 'translations' not in self.context:
            self.context['translations'] = {t.key: t for t in Translation.objects.all()}
        result = {'fr': {}, 'en': {}}
        for field in memory.FIELDS[type(item).__name__]:
            text = getattr(item, field)
            translation = self.context['translations'].get(memory.get_key(text))
            result['fr'][field] = translation.french if translation else text
            result['en'][field] = translation.english if translation else text
        return result

class PresentationPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = PresentationPhoto
        fields = ('id', 'image', 'framing', 'cutout_middle', 'cutout_front')

class PresentationSerializer(TranslatedSerializer):
    # Photos du fond d'écran animé ; elles se gèrent dans l'administration.
    photos = PresentationPhotoSerializer(many=True, read_only=True)

    class Meta:
        model = Presentation
        fields = ('id','image', 'title','description', 'firstname', 'name', 'age', 'job', 'cv', 'cv_en', 'photos', 'translations')
        extra_kwargs = {
            'image': {'required': False},
            'title': {'required': False},
            'description': {'required': False},
            'firstname': {'required': False},
            'name': {'required': False},
            'age': {'required': False},
            'job': {'required': False},
            'cv': {'required': False},
            'cv_en': {'required': False},
        }

class ExperienceSerializer(TranslatedSerializer):
    class Meta:
        model = Experience
        fields = ('id', 'date', 'imageSrc', 'title', 'location', 'description', 'status', 'translations')
        extra_kwargs = {
            'title': {'required': False},
            'description': {'required': False},
            'imageSrc': {'required': False},
            'date': {'required': False},
            'status': {'required': False},
            'location': {'required': False},
        }

    def validate(self, attrs):
        # La date est obligatoire en base : sans elle, la création renvoyait une erreur 500.
        if self.instance is None and not attrs.get('date'):
            raise serializers.ValidationError({'date': ['This field is required.']})
        return attrs

class EducationSerializer(TranslatedSerializer):
    class Meta:
        model = Education
        fields = ('id', 'date', 'imageSrc', 'title', 'level', 'location', 'status', 'description', 'translations')
        extra_kwargs = {
            'imageSrc': {'required': False},
            'title': {'required': False},
            'date': {'required': False},
            'level': {'required': False},
            'location': {'required': False},
            'description': {'required': False},
            'status': {'choices': Education.STATUS_CHOICES, 'default': 'ongoing'},
        }

class ProjectImageSerializer(TranslatedSerializer):
    class Meta:
        model = ProjectImage
        fields = ('id', 'image', 'width', 'height', 'kind', 'caption', 'translations')

class ProjectSerializer(TranslatedSerializer):
    # Étiquettes et galerie ; elles se gèrent dans l'administration.
    technologies = serializers.SlugRelatedField(many=True, read_only=True, slug_field='name')
    gallery = ProjectImageSerializer(many=True, read_only=True)

    class Meta:
        model = Project
        fields = ('id', 'name', 'imageSrc', 'techs', 'github', 'description', 'details', 'technologies', 'gallery', 'deployed', 'git_repo', 'personal', 'company', 'translations')
        extra_kwargs = {
            'imageSrc': {'required': False},
            'name': {'required': False},
            'description': {'required': False},
            'details': {'required': False},
            'techs': {'required': False},
            'github': {'required': False},
        }

    def save(self, **kwargs):
        project = super().save(**kwargs)
        if 'techs' in self.validated_data:
            project.set_technologies_from_text()
        return project

class SocialLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = SocialLink
        fields = ('id', 'iconSrc', 'name', 'link',)
        extra_kwargs = {
            'iconSrc': {'required': False},
            'name': {'required': False},
            'link': {'required': False},

        }

