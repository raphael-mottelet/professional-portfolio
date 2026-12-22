import os
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand

# Reste allumé au moins ce temps : le démarrage a réussi.
STABLE_SECONDS = 60


class Command(BaseCommand):
    help = "Lance LFM3 avec llama.cpp, à côté du backend, et le relance s'il s'arrête. Le modèle se télécharge la première fois."

    def handle(self, *args, **options):
        program = shutil.which('llama-server')
        address = urlsplit(settings.LLM_URL)
        if not settings.LLM_MODEL or not settings.LLM_URL or address.hostname not in ('localhost', '127.0.0.1'):
            self.say('Aucun modèle à lancer ici : LLM_MODEL est vide, ou LLM_URL désigne une autre machine.')
            return
        if not program:
            self.say("llama-server est introuvable : l'agent répondra par des extraits de son contexte.")
            return
        Path(settings.LLM_MODELS_DIR).mkdir(parents=True, exist_ok=True)
        command = [
            program, '-hf', settings.LLM_MODEL, '--host', '127.0.0.1', '--port', str(address.port or 80),
            '-c', '4096', '-np', '1', '--reasoning', 'off',
            # Un cœur reste libre pour servir le site.
            '-t', str(max(1, (os.cpu_count() or 2) - 1)),
        ]
        if settings.LLM_API_KEY:
            command += ['--api-key', settings.LLM_API_KEY]
        # Le modèle n'a pas à connaître les mots de passe du site.
        env = {name: value for name, value in os.environ.items() if not name.startswith(('DJANGO_', 'POSTGRES_'))}
        env |= {'LLAMA_CACHE': settings.LLM_MODELS_DIR, 'HF_HOME': settings.LLM_MODELS_DIR}
        pause = 5
        while True:
            self.say(f'Démarrage de {settings.LLM_MODEL}.')
            start = time.monotonic()
            code = subprocess.run(command, env=env).returncode
            pause = 5 if time.monotonic() - start > STABLE_SECONDS else min(300, pause * 2)
            self.say(f'llama-server arrêté (code {code}). Nouvel essai dans {pause} secondes.')
            time.sleep(pause)

    def say(self, text):
        self.stdout.write(f'[agent] {text}')
        self.stdout.flush()
