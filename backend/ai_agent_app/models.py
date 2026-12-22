from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


class AgentContext(models.Model):
    """Ce que l'agent a le droit de savoir. Ce qui n'est pas ici (ou sur le site) n'existe pas pour lui."""
    title = models.CharField('sujet', max_length=150, help_text='Par exemple : Disponibilité, Langues parlées, Méthode de travail.')
    content = models.TextField('contenu', max_length=3000, help_text="Les faits, en phrases simples, à la première personne. Une fiche par sujet. Tout ce qui est écrit ici peut être répété à un visiteur : rien de confidentiel.")
    keywords = models.CharField('mots-clés', max_length=300, blank=True, help_text='Facultatif, séparés par des virgules : autres mots, en français ou en anglais, que les visiteurs peuvent employer pour ce sujet.')
    is_active = models.BooleanField('utilisé par l\'agent', default=True)
    order = models.PositiveSmallIntegerField('ordre', default=0)
    updated = models.DateTimeField('modifié le', auto_now=True)

    class Meta:
        ordering = ['order', 'title']
        verbose_name = "fiche de contexte de l'agent"
        verbose_name_plural = "contexte de l'agent"

    def __str__(self):
        return self.title


@receiver(post_save, sender=AgentContext)
def translate_context(sender, instance, raw=False, **kwargs):
    if not raw:
        from professional_portfolio_app.translation import memory
        memory.remember(memory.get_texts(instance))


class AgentSettings(models.Model):
    """Une seule ligne : réglages de l'agent."""
    enabled = models.BooleanField('agent activé', default=True)
    use_site_content = models.BooleanField('utiliser aussi le contenu du site', default=True, help_text='Présentation, expériences, formations, projets et réseaux. Décoché : seulement la table de contexte.')
    question_retention_days = models.PositiveSmallIntegerField(
        'conservation des questions (jours)', default=92, validators=[MinValueValidator(1), MaxValueValidator(365)],
        help_text="Les questions, réponses et adresses IP plus anciennes sont effacées automatiquement, une fois par jour. "
                  "Les autres journaux, eux, sont effacés après 92 jours : au-delà, cette valeur n'a pas d'effet.")

    class Meta:
        verbose_name = "réglages de l'agent"
        verbose_name_plural = "réglages de l'agent"

    def __str__(self):
        return "Réglages de l'agent"

    def clean(self):
        if not self.pk and AgentSettings.objects.exists():
            raise ValidationError('Les réglages existent déjà.')

    @classmethod
    def load(cls):
        return cls.objects.first() or cls()


class AgentQuestion(models.Model):
    """Journal : permet de voir ce qui est demandé, et de compléter le contexte."""
    MODEL = 'model'
    EXCERPT = 'excerpt'
    REFUSED = 'refused'

    OUTCOME_CHOICES = [(MODEL, "Réponse de l'agent"), (EXCERPT, 'Extrait du contexte'), (REFUSED, 'Refusée')]
    created = models.DateTimeField('date', default=timezone.now, db_index=True)
    question = models.CharField('question', max_length=300)
    answer = models.TextField('réponse')
    outcome = models.CharField('résultat', max_length=8, choices=OUTCOME_CHOICES)
    reason = models.CharField('raison', max_length=120, blank=True)
    language = models.CharField('langue', max_length=2)
    # Vide pour les questions enregistrées avant l'ajout de ce champ.
    ip = models.GenericIPAddressField('adresse IP', null=True, blank=True, db_index=True)
    # Réponse dans les deux langues, pour que l'historique du visiteur suive le bouton de langue.
    translations = models.JSONField('traductions', default=dict, blank=True)

    class Meta:
        ordering = ['-created']
        verbose_name = "question posée à l'agent"
        verbose_name_plural = "questions posées à l'agent"

    def __str__(self):
        return self.question[:60]


class AgentConversation(AgentQuestion):
    """Entrée de l'administration : les questions et réponses regroupées par adresse IP."""
    class Meta:
        proxy = True
        verbose_name = 'conversation par adresse IP'
        verbose_name_plural = 'conversations par adresse IP'
