"""Enregistrement des événements."""
from django.core.cache import cache
from django.utils.text import slugify

from .models import TrafficEvent
from .network import describe_device


def record(kind, ip, user_agent, path, **values):
    return TrafficEvent.objects.create(
        kind=kind, ip=ip, user_agent=user_agent[:300], device=describe_device(user_agent), path=path[:200], **values)


def record_robot(ip, user_agent, path, reason):
    # Une ligne par adresse et par raison toutes les dix minutes : un robot insistant ne remplit pas la base.
    if cache.add(f'robot:{ip}:{slugify(reason)}', True, 600):
        record(TrafficEvent.ROBOT, ip, user_agent, path, element=reason[:120])
