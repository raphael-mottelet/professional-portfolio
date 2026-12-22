"""Photos du fond d'écran animé : préparation, administration et API."""
import io
import re
from pathlib import Path

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image, ImageChops

from professional_portfolio_app import photos
from professional_portfolio_app.models import PresentationPhoto

URL = '/admin/professional_portfolio_app/presentation/{}/change/'


def photo(size=(4400, 3300), color='red', fmt='JPEG', **options):
    buffer = io.BytesIO()
    Image.new('RGB', size, color).save(buffer, fmt, **options)
    return buffer.getvalue()


def form(item, *rows, new=(), watermark=True):
    """rows : photos déjà envoyées, reconnues par leur id ; new : fichiers du champ unique."""
    data = {f: getattr(item, f) for f in ('title', 'description', 'firstname', 'name', 'age', 'job')}
    data.update({'photos-TOTAL_FORMS': len(rows), 'photos-INITIAL_FORMS': len(rows), 'new_photos': list(new)})
    if watermark:
        data['new_watermark'] = 'on'
    for i, row in enumerate(rows):
        data.update({f'photos-{i}-{k}': v for k, v in {'presentation': item.pk, 'framing': 'center', 'order': i, **row}.items()})
    return data


def api(client, item):
    return client.get(f'/get_presentation/presentation/{item.pk}/details/').json()['photos']


def upload(name='a.jpg', **options):
    return SimpleUploadedFile(name, photo(**options))


def test_admin_adds_orders_and_removes_photos(admin, anonymous, items):
    item, url = items['presentation'], URL.format(items['presentation'].pk)
    assert api(anonymous, item) == []

    # Plusieurs photos d'un coup, dans l'ordre choisi.
    assert admin.post(url, form(item, new=[upload('b.jpg'), upload('a.png', fmt='PNG')])).status_code == 302
    first, second = PresentationPhoto.objects.all()
    assert (Path(first.image.name).stem, Path(second.image.name).stem) == ('b', 'a')
    assert not any(p['cutout_middle'] or p['cutout_front'] for p in api(anonymous, item))
    assert api(anonymous, item)[0]['image'] == f'http://testserver{first.image.url}'
    assert anonymous.get(first.image.url)['Content-Type'] == 'image/jpeg'

    # Changer l'ordre et le cadrage ne retraite pas les photos.
    names = [first.image.name, second.image.name]
    admin.post(url, form(item, {'id': first.pk, 'order': 9, 'framing': 'top', 'watermark': 'on'}, {'id': second.pk, 'watermark': 'on'}))
    assert [p['framing'] for p in api(anonymous, item)] == ['center', 'top']
    assert {p.image.name for p in PresentationPhoto.objects.all()} == set(names)

    # Retirer une photo en ajoutant une autre : l'ancien fichier disparaît.
    path = Path(first.image.path)
    admin.post(url, form(item, {'id': first.pk, 'DELETE': 'on'}, {'id': second.pk, 'watermark': 'on'}, new=[upload('c.jpg')]))
    assert [Path(p.image.name).stem for p in PresentationPhoto.objects.all()] == ['a', 'c']
    assert not path.exists()


def test_only_one_file_input_for_the_background(admin, items):
    PresentationPhoto.objects.create(presentation=items['presentation'], image=upload())
    page = admin.get(URL.format(items['presentation'].pk)).content.decode()
    files = re.findall(r'<input type="file" name="([^"]+)"([^>]*)>', page)
    # Le portrait, les CV français et anglais (des PDF, pas des photos), et un champ unique qui accepte plusieurs photos.
    assert [name for name, _ in files] == ['image', 'cv', 'cv_en', 'new_photos'] and 'multiple' in files[3][1]
    assert 'découpe' not in page


def test_photo_is_reduced_upright_and_without_metadata(items):
    exif = Image.Exif()
    exif[0x0112] = 6  # photo prise à la verticale
    exif[0x010F] = 'Appareil'
    item = PresentationPhoto.objects.create(presentation=items['presentation'], image=upload(exif=exif))
    with Image.open(item.image.path) as image:
        assert image.size == (2400, 3200)
        # Il ne reste que la signature du filigrane.
        assert set(image.getexif()) == {0x8298, 0x9C9D}
        assert image.getexif()[0x8298] == '(c) Raphael Mottelet'


@pytest.mark.parametrize('name,content', [('faux.jpg', b'pas une photo'), ('page.html', b'<script>'), ('gros.png', None)])
def test_bad_photo_is_refused(name, content, admin, items):
    item = items['presentation']
    content = content or photo((2, 2)) + b'0' * (25 * 1024 * 1024)
    response = admin.post(URL.format(item.pk), form(item, new=[upload(), SimpleUploadedFile(name, content)]))
    assert response.status_code == 200
    assert not PresentationPhoto.objects.exists()


def test_deleting_the_presentation_deletes_its_files(admin, items):
    item = PresentationPhoto.objects.create(presentation=items['presentation'], image=upload())
    path = Path(item.image.path)
    admin.delete(f"/get_presentation/presentation/{items['presentation'].pk}/destroy/")
    assert not path.exists()


def cutout(size=(440, 330), mode='RGBA'):
    """La moitié basse est gardée."""
    image = Image.new(mode, size, 0)
    image.paste({'RGBA': (9, 9, 9, 255), 'L': 255}[mode], (0, size[1] // 2, *size))
    buffer = io.BytesIO()
    image.save(buffer, 'PNG')
    return SimpleUploadedFile('decoupe.png', buffer.getvalue())


@pytest.mark.parametrize('mode', ['RGBA', 'L'])
def test_cutout_keeps_only_the_shape(mode, anonymous, items):
    saved = PresentationPhoto.objects.create(presentation=items['presentation'], image=upload(), cutout_middle=cutout(mode=mode))
    with Image.open(saved.cutout_middle.path) as image:
        assert image.mode == 'LA'
        assert (image.getpixel((5, 5))[1], image.getpixel((5, 320))[1]) == (0, 255)
    assert api(anonymous, items['presentation'])[0]['cutout_middle'].endswith('.png')

    # Elle ne reste pas sur une autre photo.
    path = Path(saved.cutout_middle.path)
    saved.image = upload()
    saved.save()
    assert api(anonymous, items['presentation'])[0]['cutout_middle'] is None
    assert not path.exists()


def test_cutout_must_match_the_photo(items):
    item = PresentationPhoto(presentation=items['presentation'], image=upload(), cutout_front=cutout((400, 400)))
    with pytest.raises(ValidationError, match='mêmes proportions'):
        item.full_clean()


def test_three_photos_at_most(admin, items):
    item, url = items['presentation'], URL.format(items['presentation'].pk)
    small = lambda count: [upload(size=(40, 30)) for _ in range(count)]
    response = admin.post(url, form(item, new=small(4)))
    assert response.status_code == 200 and '3 photos au maximum' in response.content.decode()
    admin.post(url, form(item, new=small(2)))
    rows = [{'id': p.pk, 'watermark': 'on'} for p in PresentationPhoto.objects.all()]
    assert admin.post(url, form(item, *rows, new=small(2))).status_code == 200
    rows[0]['DELETE'] = 'on'
    assert admin.post(url, form(item, *rows, new=small(2))).status_code == 302
    assert PresentationPhoto.objects.count() == 3


def has_mark(path):
    """La photo d'origine est unie : tout écart de couleur vient du filigrane."""
    with Image.open(path) as image:
        return max(high - low for low, high in image.convert('RGB').getextrema()) > 60


def test_watermark_is_written_at_upload(items):
    marked = PresentationPhoto.objects.create(presentation=items['presentation'], image=upload())
    plain = PresentationPhoto.objects.create(presentation=items['presentation'], image=upload(), watermark=False)
    assert has_mark(marked.image.path) and marked.has_watermark
    assert not has_mark(plain.image.path) and not plain.has_watermark
    with Image.open(plain.image.path) as image:
        assert not image.getexif()


def test_watermark_is_written_once_and_can_be_asked_later(admin, items):
    item = PresentationPhoto.objects.create(presentation=items['presentation'], image=upload(), watermark=False)
    url, before = URL.format(items['presentation'].pk), Path(item.image.path)
    admin.post(url, form(items['presentation'], {'id': item.pk, 'watermark': 'on'}))
    item.refresh_from_db()
    assert has_mark(item.image.path) and not before.exists()
    name = item.image.name
    admin.post(url, form(items['presentation'], {'id': item.pk, 'watermark': 'on', 'order': 5}))
    item.refresh_from_db()
    assert (item.image.name, item.order) == (name, 5)
    # Impossible de l'effacer d'un fichier : il faut renvoyer la photo.
    response = admin.post(url, form(items['presentation'], {'id': item.pk}))
    assert response.status_code == 200 and "renvoyer la photo d'origine" in response.content.decode().replace('&#x27;', "'")
    admin.post(url, form(items['presentation'], {'id': item.pk, 'DELETE': 'on'}, new=[upload()], watermark=False))
    item = PresentationPhoto.objects.get()
    assert not has_mark(item.image.path) and not item.has_watermark


@pytest.mark.parametrize('framing', ['center', 'top', 'bottom', 'left', 'right'])
@pytest.mark.parametrize('size', [(2600, 1160), (1200, 800), (900, 1600)])
def test_watermark_stays_visible_on_every_screen(framing, size):
    """Le texte entier tient dans ce que montrent un téléphone, un ordinateur et un grand écran."""
    image = photos.add_watermark(Image.new('RGB', size, 'red'), framing)
    left, top, right, bottom = ImageChops.difference(image, Image.new('RGB', size, 'red')).convert('L').point(lambda v: 255 * (v > 8)).getbbox()
    x, y = photos.FRAMING[framing]
    for ratio in (390 / 844, 16 / 9, 1440 / 900):
        shown = min(size[0], size[1] * ratio), min(size[1], size[0] / ratio)
        start = x * (size[0] - shown[0]), y * (size[1] - shown[1])
        assert start[0] <= left < right <= start[0] + shown[0]
        assert start[1] <= top < bottom <= start[1] + shown[1]
