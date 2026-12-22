import gzip
import os
import shutil
import tempfile
import time
import urllib.error
import urllib.request
from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from visitors_app import geo

# Base libre de DB-IP (CC BY 4.0), publiée chaque mois.
URL = 'https://download.db-ip.com/free/dbip-city-lite-{year}-{month:02d}.mmdb.gz'
# Au-delà, une nouvelle version est recherchée.
MAX_AGE_DAYS = 32


def months(today):
    """Le mois en cours, puis le précédent : la base du mois n'est pas toujours publiée dès le 1er."""
    previous = (today.year - (today.month == 1), 12 if today.month == 1 else today.month - 1)
    return [(today.year, today.month), previous]


class Command(BaseCommand):
    help = "Télécharge la base de géolocalisation des adresses IP (une centaine de Mo), si elle est absente ou a plus d'un mois."

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Télécharger même si la base est récente.')

    def handle(self, *args, force=False, **options):
        path = geo.database_path()
        if not force and os.path.isfile(path) and time.time() - os.path.getmtime(path) < MAX_AGE_DAYS * 86400:
            self.stdout.write('Base de géolocalisation à jour.')
            return
        os.makedirs(settings.GEOIP_DIR, exist_ok=True)
        errors = []
        for year, month in months(date.today()):
            url = URL.format(year=year, month=month)
            try:
                self.download(url, path)
            except (OSError, ValueError, EOFError, RuntimeError) as error:
                errors.append(f'{url} : {error}')
                continue
            self.stdout.write(f'Base de géolocalisation installée ({year}-{month:02d}).')
            return
        raise CommandError('Base de géolocalisation introuvable. ' + ' ; '.join(errors))

    def download(self, url, path):
        self.stdout.write(f'Téléchargement de {url}...')
        request = urllib.request.Request(url, headers={'User-Agent': 'portfolio-geoip'})
        handle, temporary = tempfile.mkstemp(dir=settings.GEOIP_DIR, suffix='.part')
        try:
            with os.fdopen(handle, 'wb') as output, urllib.request.urlopen(request, timeout=120) as response, \
                    gzip.GzipFile(fileobj=response) as archive:
                shutil.copyfileobj(archive, output)
            # Un fichier illisible ne remplace jamais une base qui fonctionne.
            geo.maxminddb.open_database(temporary).close()
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.remove(temporary)
