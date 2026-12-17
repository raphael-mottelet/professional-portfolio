from pathlib import Path

from django.core.exceptions import ValidationError

MAX_UPLOAD_SIZE = 5 * 1024 * 1024
ICON_EXTENSIONS = {'.svg', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico'}
MAX_PHOTO_SIZE = 25 * 1024 * 1024


def validate_upload_size(file):
    # Un fichier déjà enregistré n'est pas revérifié : seule la nouvelle version compte.
    if getattr(file, '_committed', False):
        return
    if file.size > MAX_UPLOAD_SIZE:
        raise ValidationError('Fichier trop volumineux : 5 Mo maximum.')


def validate_icon_extension(file):
    if getattr(file, '_committed', False):
        return
    if Path(file.name).suffix.lower() not in ICON_EXTENSIONS:
        raise ValidationError('Format non autorisé : utilisez une image (svg, png, jpg, gif, webp, ico).')


def validate_photo_size(file):
    if getattr(file, '_committed', False):
        return
    if file.size > MAX_PHOTO_SIZE:
        raise ValidationError('Photo trop volumineuse : 25 Mo maximum.')
