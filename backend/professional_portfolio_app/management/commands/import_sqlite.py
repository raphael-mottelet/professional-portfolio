import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from django.db import models, transaction

from professional_portfolio_app.models import Education, Experience, Presentation, Project, SocialLink


class Command(BaseCommand):
    help = "Copie le contenu de l'ancienne base SQLite dans la base actuelle. Rien n'est modifié ni supprimé, et relancer la commande ne crée pas de doublon."

    def add_arguments(self, parser):
        parser.add_argument('--file', default=str(Path(settings.BASE_DIR, 'db.sqlite3')), help='Fichier SQLite à lire.')
        parser.add_argument('--with-presentation', action='store_true', help="Ajouter aussi la présentation s'il en existe déjà une (le site affichera les deux).")

    def handle(self, *args, file, with_presentation, **options):
        path = Path(file).resolve()
        if not path.is_file():
            raise CommandError(f'Fichier introuvable : {path}')
        connection = sqlite3.connect(f'{path.as_uri()}?mode=ro&immutable=1', uri=True)
        connection.row_factory = sqlite3.Row
        try:
            # Tout ou rien : une erreur en cours de route n'ajoute rien.
            with transaction.atomic():
                for model in (Presentation, Experience, Education, Project, SocialLink):
                    self.copy(connection, model, with_presentation)
        except sqlite3.Error as error:
            raise CommandError(f'Lecture impossible de {path} : {error}') from error
        finally:
            connection.close()

    def copy(self, connection, model, with_presentation):
        name = model._meta.model_name
        rows = connection.execute(f'SELECT * FROM "{model._meta.db_table}" ORDER BY id').fetchall()
        # Des fiches identiques dans l'ancienne base sont toutes copiées, mais une seule fois chacune.
        done = set()
        added = 0
        for row in rows:
            values = {f.name: row[f.column] for f in model._meta.concrete_fields if not f.primary_key and f.column in row.keys()}
            missing = []
            for field in model._meta.concrete_fields:
                if isinstance(field, models.FileField) and values.get(field.name) and not default_storage.exists(values[field.name]):
                    missing.append(values[field.name])
                    if field.blank:
                        values[field.name] = ''
            existing = model.objects.filter(**values).exclude(pk__in=done).first()
            if existing:
                done.add(existing.pk)
                continue
            if model is Presentation and model.objects.exists() and not with_presentation:
                self.stdout.write('  présentation non copiée : il y en a déjà une (--with-presentation pour l\'ajouter quand même)')
                continue
            item = model.objects.create(**values)
            if model is Project:
                # Texte gardé tel quel : il sert à reconnaître la fiche si la commande est relancée.
                item.set_technologies_from_text(rewrite=False)
            done.add(item.pk)
            added += 1
            for image in missing:
                self.stdout.write(f'  image absente du dossier media : {image}')
        self.stdout.write(f'{name} : {added} ajouté(s), {len(rows)} dans l\'ancienne base')
