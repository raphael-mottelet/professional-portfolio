"""Réglages de test : base SQLite en mémoire, aucun réseau, aucun secret réel."""
import os
import tempfile

os.environ['DJANGO_SECRET_KEY'] = 'cle-de-test-uniquement-sans-valeur-0123456789-abcdefghij'
os.environ['DJANGO_DEBUG'] = 'False'
os.environ['DJANGO_HTTPS'] = 'False'

from backend.settings import *  # noqa: E402,F401,F403

DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
MEDIA_ROOT = tempfile.mkdtemp(prefix='portfolio-tests-')
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
LLM_URL = ''
# Aucun modèle pendant les tests : ils ne dépendent pas d'un téléchargement.
TRANSLATION_MODELS_DIR = tempfile.mkdtemp(prefix='portfolio-modeles-')
