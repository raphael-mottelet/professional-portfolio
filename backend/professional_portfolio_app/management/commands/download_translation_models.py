import io
import urllib.request
import zipfile
from pathlib import PurePosixPath

from django.core.management.base import BaseCommand, CommandError

from professional_portfolio_app.translation import engine

# Modèles publiés par le projet libre Argos Translate (https://www.argosopentech.com).
URL = 'https://argos-net.com/v1/translate-{}_{}-1_9.argosmodel'


class Command(BaseCommand):
    help = 'Télécharge une fois les modèles de traduction français/anglais. Ensuite, tout se passe hors ligne.'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Télécharger à nouveau les modèles déjà présents.')

    def handle(self, *args, force=False, **options):
        for source, target in (('fr', 'en'), ('en', 'fr')):
            if engine.is_available(source, target) and not force:
                self.stdout.write(f'Modèle {source} → {target} déjà présent.')
                continue
            url = URL.format(source, target)
            self.stdout.write(f'Téléchargement du modèle {source} → {target} (une centaine de Mo)...')
            try:
                request = urllib.request.Request(url, headers={'User-Agent': 'portfolio-translation'})
                with urllib.request.urlopen(request, timeout=60) as response:
                    content = response.read()
                self.extract(content, engine.model_folder(source, target))
            except (OSError, zipfile.BadZipFile) as error:
                raise CommandError(f'Impossible de récupérer {url} : {error}') from error
            if not engine.is_available(source, target):
                raise CommandError(f'Le fichier reçu de {url} ne contient pas le modèle attendu.')
        engine._load.cache_clear()
        self.stdout.write('Modèles prêts. Lancez maintenant : python manage.py translate_content')

    @staticmethod
    def extract(content, folder):
        """Ne garde que ce qui sert à traduire, à plat dans le dossier du modèle."""
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            for info in archive.infolist():
                # Premier niveau : le nom du paquet.
                parts = PurePosixPath(info.filename).parts[1:]
                wanted = parts and (parts[0] == 'model' or parts in (('sentencepiece.model',), ('bpe.model',), ('metadata.json',)))
                if info.is_dir() or not wanted or '..' in parts:
                    continue
                path = folder.joinpath(*parts)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.read(info))
