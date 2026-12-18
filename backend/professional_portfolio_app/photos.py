"""Prépare les photos du fond d'écran animé."""
import io
import unicodedata
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

MAX_SIZE = (3200, 3200)
MAX_CUTOUT_SIZE = (2560, 2560)
MAX_GALLERY_SIZE = (2400, 2400)


def _open(file):
    file.open('rb')
    return ImageOps.exif_transpose(Image.open(file))


# Police libre (DejaVu), proche de celle du site, et qui connaît les accents.
FONT = str(Path(__file__).parent / 'fonts' / 'DejaVuSans.ttf')

# Écrans les plus étroits et les plus larges : la photo les remplit, donc ses bords sont coupés.
SCREENS = (0.46, 2.1)
FRAMING = {'center': (0.5, 0.5), 'top': (0.5, 0), 'bottom': (0.5, 1), 'left': (0, 0.5), 'right': (1, 0.5)}


def _get_visible_box(size, framing):
    """Partie de la photo visible sur tous les écrans, selon son cadrage."""
    width, height = size
    x, y = FRAMING[framing]
    boxes = []
    for ratio in SCREENS:
        shown = (min(width, height * ratio), min(height, width / ratio))
        left, top = x * (width - shown[0]), y * (height - shown[1])
        boxes.append((left, top, left + shown[0], top + shown[1]))
    return tuple(choose(values) for choose, values in zip((max, max, min, min), zip(*boxes)))


def add_watermark(image, framing=None):
    """Écrit WATERMARK_TEXT sur l'image : en bas de la zone toujours visible, ou dans le coin s'il n'y a pas de recadrage."""
    text = settings.WATERMARK_TEXT
    left, top, right, bottom = _get_visible_box(image.size, framing) if framing else (0, 0, *image.size)
    target = (right - left) * (0.62 if framing else 0.24)
    font = ImageFont.truetype(FONT, 100)
    font = ImageFont.truetype(FONT, max(10, min(100 * target / font.getlength(text), (bottom - top) * 0.06)))
    # Tout en bas du fond d'écran, sous le trait animé qui invite à défiler.
    margin = (bottom - top) * (0.018 if framing else 0.03)
    position = ((left + right) / 2, bottom - margin) if framing else (right - margin, bottom - margin)
    anchor = 'md' if framing else 'rd'
    # Blanc translucide sur une ombre douce : lisible sur un ciel comme sur une forêt, sans attirer l'œil.
    shadow = Image.new('RGBA', image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text(position, text, font=font, anchor=anchor, fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(font.size / 8))
    ImageDraw.Draw(shadow).text(position, text, font=font, anchor=anchor, fill=(255, 255, 255, 165))
    return Image.alpha_composite(image.convert('RGBA'), shadow).convert(image.mode)


def _get_signature():
    """Droits d'auteur dans les données cachées du fichier : ils le suivent s'il est téléchargé."""
    text = settings.WATERMARK_TEXT
    exif = Image.Exif()
    # « Copyright » n'accepte pas les accents ; Windows lit la version complète dans « Auteurs ».
    exif[0x8298] = unicodedata.normalize('NFKD', text.replace('©', '(c)')).encode('ascii', 'ignore').decode()
    exif[0x9C9D] = (text.replace('©', '').strip() + '\0').encode('utf-16-le')
    return exif.tobytes()


def optimize_photo(file, framing=None):
    """Renvoie un JPEG léger, remis à l'endroit et sans données cachées (position GPS, appareil...).

    Avec un cadrage, le filigrane est ajouté.
    """
    image = _open(file).convert('RGB')
    image.thumbnail(MAX_SIZE, Image.Resampling.LANCZOS)
    if framing:
        image = add_watermark(image, framing)
    buffer = io.BytesIO()
    image.save(buffer, 'JPEG', quality=80, optimize=True, progressive=True, exif=_get_signature() if framing else b'')
    return ContentFile(buffer.getvalue(), name=f'{Path(file.name).stem}.jpg')


def optimize_gallery(file, watermark=False):
    """Renvoie un WebP léger. Un PNG (diagramme, capture d'écran) reste sans perte : ses textes fins seraient flous."""
    file.open('rb')
    source = Image.open(file)
    # Remettre l'image à l'endroit fait oublier son format d'origine : il est lu avant.
    is_png = source.format == 'PNG'
    image = ImageOps.exif_transpose(source)
    is_drawing = is_png or 'A' in image.getbands() or 'transparency' in image.info
    image = image.convert('RGBA' if is_drawing else 'RGB')
    image.thumbnail(MAX_GALLERY_SIZE, Image.Resampling.LANCZOS)
    if watermark:
        image = add_watermark(image)
    buffer = io.BytesIO()
    image.save(buffer, 'WEBP', lossless=is_drawing, quality=82, method=4, exif=_get_signature() if watermark else b'')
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
