"""Prépare les photos du fond d'écran animé."""
import io
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

MAX_SIZE = (3200, 3200)
MAX_CUTOUT_SIZE = (2560, 2560)
MAX_GALLERY_SIZE = (2400, 2400)


def _open(file):
    file.open('rb')
    return ImageOps.exif_transpose(Image.open(file))


def optimize_photo(file):
    """Renvoie un JPEG léger, remis à l'endroit et sans données cachées (position GPS, appareil...)."""
    image = _open(file).convert('RGB')
    image.thumbnail(MAX_SIZE, Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, 'JPEG', quality=80, optimize=True, progressive=True)
    return ContentFile(buffer.getvalue(), name=f'{Path(file.name).stem}.jpg')


def optimize_gallery(file):
    """Renvoie un WebP léger. Un PNG (diagramme, capture d'écran) reste sans perte : ses textes fins seraient flous."""
    file.open('rb')
    source = Image.open(file)
    # Remettre l'image à l'endroit fait oublier son format d'origine : il est lu avant.
    is_png = source.format == 'PNG'
    image = ImageOps.exif_transpose(source)
    is_drawing = is_png or 'A' in image.getbands() or 'transparency' in image.info
    image = image.convert('RGBA' if is_drawing else 'RGB')
    image.thumbnail(MAX_GALLERY_SIZE, Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, 'WEBP', lossless=is_drawing, quality=82, method=4)
    return ContentFile(buffer.getvalue(), name=f'{Path(file.name).stem}.webp')


def optimize_cutout(file):
    """Ne garde que la forme : le site y affiche la photo elle-même, en pleine qualité.

    Sans transparence, l'image est lue comme un pochoir : blanc = gardé, noir = retiré.
    """
    image = _open(file)
    has_alpha = 'A' in image.getbands() or 'transparency' in image.info
    shape = image.convert('RGBA').getchannel('A') if has_alpha else image.convert('L')
    shape.thumbnail(MAX_CUTOUT_SIZE, Image.Resampling.LANCZOS)
    result = Image.merge('LA', (Image.new('L', shape.size, 255), shape))
    buffer = io.BytesIO()
    result.save(buffer, 'PNG', optimize=True)
    return ContentFile(buffer.getvalue(), name=f'{Path(file.name).stem}.png')


def same_shape(photo, cutout):
    """Vrai si les deux images ont les mêmes proportions, à 1 % près."""
    ratios = []
    for file in (photo, cutout):
        width, height = _open(file).size
        ratios.append(width / height)
    return abs(ratios[0] / ratios[1] - 1) < 0.01
