from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .photos import optimize_cutout, optimize_gallery, optimize_photo, same_shape
from .translation import memory
from .validators import validate_icon_extension, validate_photo_size, validate_upload_size

class Presentation(models.Model):
    image = models.ImageField(upload_to='presentation_images/', validators=[validate_upload_size])
    title = models.CharField(max_length=255)
    description = models.TextField()
    firstname = models.CharField(max_length=255,default='')
    name = models.CharField(max_length=255,default='')
    age = models.CharField(max_length=255,default='')
    job = models.CharField(max_length=255,default='')

    def __str__(self):
        return self.title

class PresentationPhoto(models.Model):
    """Photo du fond d'écran animé au défilement, dans la partie présentation."""
    FRAMING_CHOICES = [
        ('center', 'Centre'),
        ('top', 'Haut'),
        ('bottom', 'Bas'),
        ('left', 'Gauche'),
        ('right', 'Droite'),
    ]
    presentation = models.ForeignKey(Presentation, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField('photo', upload_to='presentation_photos/', validators=[validate_photo_size], help_text='JPG, PNG ou WebP, 25 Mo maximum, de préférence en paysage et large de 1920 pixels ou plus.')
    framing = models.CharField('partie à garder visible', max_length=10, choices=FRAMING_CHOICES, default='center', help_text="La photo remplit l'écran : ce choix indique ce qu'il ne faut pas couper, surtout sur mobile.")
    cutout_middle = models.ImageField('découpe du plan moyen', upload_to='presentation_photos/', blank=True, validators=[validate_photo_size], help_text="Facultatif. PNG de même proportion que la photo : opaque sur le plan à détacher (des montagnes, par exemple), transparent ailleurs. Le titre passe derrière ce plan.")
    cutout_front = models.ImageField('découpe du premier plan', upload_to='presentation_photos/', blank=True, validators=[validate_photo_size], help_text='Facultatif. Même principe, pour ce qui est le plus proche (des arbres, une personne...).')
    order = models.PositiveSmallIntegerField('ordre', default=0, help_text='Les photos défilent du plus petit au plus grand.')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = "photo du fond d'écran animé"
        verbose_name_plural = "photos du fond d'écran animé"

    def __str__(self):
        return f'Photo {self.order}'

    FILES = {'image': optimize_photo, 'cutout_middle': optimize_cutout, 'cutout_front': optimize_cutout}

    def clean(self):
        super().clean()
        for name in ('cutout_middle', 'cutout_front'):
            cutout = getattr(self, name)
            if cutout and self.image and not same_shape(self.image, cutout):
                raise ValidationError({name: "Cette découpe n'a pas les mêmes proportions que la photo : elles ne se superposeraient pas."})

    def save(self, *args, **kwargs):
        old = PresentationPhoto.objects.filter(pk=self.pk).first() if self.pk else None
        for name, optimize in self.FILES.items():
            file = getattr(self, name)
            if file and not file._committed:
                setattr(self, name, optimize(file))
        super().save(*args, **kwargs)
        for name in self.FILES:
            file = getattr(old, name, None)
            if file and file.name != getattr(self, name).name:
                file.delete(save=False)


@receiver(post_delete, sender=PresentationPhoto)
def delete_photo_file(sender, instance, **kwargs):
    """Retirer une photo libère aussi la place qu'elle occupe sur le disque."""
    for name in PresentationPhoto.FILES:
        file = getattr(instance, name)
        if file:
            file.delete(save=False)


class Experience(models.Model):
    ONGOING = 'ongoing'
    TERMINATED = 'terminated'
    
    STATUS_CHOICES = [
        (ONGOING, 'Ongoing'),
        (TERMINATED, 'Terminated'),
    ]
    date = models.DateField()
    imageSrc = models.ImageField(upload_to='experience_images/', default='default_image.jpg', validators=[validate_upload_size])
    title = models.CharField(max_length=255)
    location = models.CharField(max_length=100, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ongoing')
    description = models.TextField()

    def __str__(self):
        return self.title

class Education(models.Model):
    ONGOING = 'ongoing'
    TERMINATED = 'terminated'
    
    STATUS_CHOICES = [
        (ONGOING, 'Ongoing'),
        (TERMINATED, 'Terminated'),
    ]
    date = models.CharField(max_length=50)
    imageSrc = models.ImageField(upload_to='education_images/', blank=True, validators=[validate_upload_size])
    title = models.CharField(max_length=255)
    level = models.CharField(max_length=255)
    location = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ongoing')
    description = models.TextField()

    def __str__(self):
        return self.title

class Technology(models.Model):
    """Étiquette affichée sur les fiches de projet."""
    name = models.CharField('nom', max_length=60, unique=True)
    order = models.PositiveSmallIntegerField('priorité', default=10, help_text="Les plus petits nombres s'affichent en premier : utile quand une fiche n'a pas la place de tout montrer.")

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'technologie'
        verbose_name_plural = 'technologies'

    def __str__(self):
        return self.name


class Project(models.Model):
    name = models.CharField(max_length=255)
    imageSrc = models.ImageField(upload_to='project_images/', blank=True, validators=[validate_upload_size])
    description = models.TextField(default='')
    details = models.TextField('description détaillée', blank=True, help_text="Affichée seulement sur la page du projet : contexte, rôle, choix techniques, résultats... Une ligne vide sépare deux paragraphes.")
    techs = models.CharField(max_length=500, blank=True, help_text='Saisie rapide, séparée par des virgules : chaque nom devient une étiquette. Se met à jour seul quand les technologies ci-dessous changent.')
    technologies = models.ManyToManyField(Technology, blank=True, related_name='projects', verbose_name='technologies', help_text="Étiquettes de la fiche. Taper un nom pour le chercher, ou « + » pour l'ajouter.")
    github = models.URLField(blank=True, null=True)

    def __str__(self):
        return self.name

    def set_technologies_from_text(self, others=(), rewrite=True):
        """« ReactJS, Django » devient deux étiquettes, créées si besoin."""
        chosen = list(others)
        for name in dict.fromkeys(part.strip()[:60].strip() for part in self.techs.split(',')):
            if name:
                chosen.append(Technology.objects.filter(name__iexact=name).first() or Technology.objects.create(name=name))
        self.technologies.set(chosen)
        if rewrite:
            self.set_text_from_technologies()

    def set_text_from_technologies(self):
        """Garde le champ « techs » à jour : la recherche, l'agent et l'API le lisent."""
        text = ''
        for technology in self.technologies.all():
            longer = f'{text}, {technology.name}' if text else technology.name
            if len(longer) > 500:
                break
            text = longer
        if text != self.techs:
            self.techs = text
            self.save(update_fields=['techs'])


class ProjectImage(models.Model):
    """Image de la galerie d'un projet."""
    KIND_CHOICES = [
        ('preview', 'Aperçu'),
        ('diagram', 'Diagramme'),
        ('architecture', 'Architecture'),
        ('other', 'Autre'),
    ]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='gallery')
    image = models.ImageField('image', upload_to='project_gallery/', validators=[validate_photo_size], width_field='width', height_field='height', help_text='JPG, PNG ou WebP, 25 Mo maximum.')
    kind = models.CharField('type', max_length=12, choices=KIND_CHOICES, default='preview')
    caption = models.CharField('légende', max_length=200, blank=True)
    order = models.PositiveSmallIntegerField('ordre', default=0, help_text='Du plus petit au plus grand.')
    width = models.PositiveIntegerField(editable=False, default=0)
    height = models.PositiveIntegerField(editable=False, default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'image de la galerie'
        verbose_name_plural = 'galerie (la première image sert de vignette si le projet n\'en a pas)'

    def __str__(self):
        return self.caption or f'{self.get_kind_display()} {self.order}'

    def save(self, *args, **kwargs):
        old = ProjectImage.objects.filter(pk=self.pk).first() if self.pk else None
        if self.image and not self.image._committed:
            self.image = optimize_gallery(self.image)
        super().save(*args, **kwargs)
        if old and old.image.name != self.image.name:
            old.image.delete(save=False)


@receiver(post_delete, sender=ProjectImage)
def delete_gallery_file(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)


class SocialLink(models.Model):
    iconSrc = models.FileField(max_length=255, default='social_icons', validators=[validate_icon_extension, validate_upload_size])
    name = models.CharField(max_length=255)
    link = models.URLField(blank=True, null=True)

    def __str__(self):
        return self.name


class Translation(models.Model):
    """Versions française et anglaise d'un texte du site, modifiables dans l'administration."""
    PENDING = 'pending'
    AUTOMATIC = 'automatic'
    MANUAL = 'manual'

    STATUS_CHOICES = [
        (PENDING, 'En attente'),
        (AUTOMATIC, 'Automatique'),
        (MANUAL, 'Corrigée à la main'),
    ]
    key = models.CharField(max_length=64, unique=True, editable=False)
    source = models.TextField('texte saisi', editable=False)
    french = models.TextField('français')
    english = models.TextField('anglais')
    status = models.CharField('statut', max_length=10, choices=STATUS_CHOICES, default=PENDING, editable=False)

    class Meta:
        ordering = ['source']
        verbose_name = 'traduction'
        verbose_name_plural = 'traductions'

    def __str__(self):
        return self.source[:60]


@receiver(post_save)
def translate_saved_item(sender, instance, raw=False, **kwargs):
    """Chaque texte ajouté ou modifié est traduit à l'enregistrement."""
    if not raw and sender in (Presentation, Experience, Education, Project, ProjectImage):
        memory.remember(memory.get_texts(instance))
