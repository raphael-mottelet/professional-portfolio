from django.db import models
from django.db.models import Q
from django.utils import timezone


class TrafficEvent(models.Model):
    """Une page vue, un clic, ou un robot refusé."""
    VIEW = 'view'
    CLICK = 'click'
    ROBOT = 'robot'

    KIND_CHOICES = [(VIEW, 'Page vue'), (CLICK, 'Clic'), (ROBOT, 'Robot refusé')]
    kind = models.CharField('type', max_length=5, choices=KIND_CHOICES)
    created = models.DateTimeField('date', default=timezone.now, db_index=True)
    path = models.CharField('page', max_length=200)
    category = models.CharField('catégorie', max_length=40, blank=True)
    element = models.CharField('élément', max_length=120, blank=True)
    ip = models.GenericIPAddressField('adresse IP', db_index=True)
    device = models.CharField('appareil', max_length=40, blank=True)
    referrer = models.CharField('provenance', max_length=120, blank=True)
    user_agent = models.CharField('navigateur', max_length=300, blank=True)

    class Meta:
        ordering = ['-created']
        verbose_name = 'événement'
        verbose_name_plural = 'événements (détail)'

    def __str__(self):
        return f'{self.get_kind_display()} {self.element or self.path}'


class TrafficDashboard(TrafficEvent):
    """Entrée de l'administration qui affiche le tableau de bord."""
    class Meta:
        proxy = True
        verbose_name = 'tableau de bord du trafic'
        verbose_name_plural = 'Tableau de bord du trafic'


class BlockedAddress(models.Model):
    """Adresse refusée. Un blocage automatique se lève en réussissant le captcha, un blocage manuel non."""
    ip = models.GenericIPAddressField('adresse IP', unique=True)
    reason = models.CharField('raison', max_length=120, blank=True)
    automatic = models.BooleanField('automatique', default=False, editable=False)
    created = models.DateTimeField('depuis', default=timezone.now, editable=False)
    until = models.DateTimeField("jusqu'au", null=True, blank=True, help_text='Vide : sans limite de durée.')

    class Meta:
        ordering = ['-created']
        verbose_name = 'adresse bloquée'
        verbose_name_plural = 'adresses bloquées'

    def __str__(self):
        return self.ip

    @classmethod
    def active(cls, ip):
        return cls.objects.filter(ip=ip).filter(Q(until=None) | Q(until__gt=timezone.now())).first()
