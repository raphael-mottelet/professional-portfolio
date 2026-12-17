"""Photos du fond d'écran animé : préparation, administration et API."""
import io
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from professional_portfolio_app.models import PresentationPhoto

URL = '/admin/professional_portfolio_app/presentation/{}/change/'


def photo(size=(4400, 3300), color='red', fmt='JPEG', **options):
    buffer = io.BytesIO()
    Image.new('RGB', size, color).save(buffer, fmt, **options)
    return buffer.getvalue()


def form(item, *rows):
    """rows : dictionnaires des lignes de photos ; une ligne existante contient son id."""
    data = {f: getattr(item, f) for f in ('title', 'description', 'firstname', 'name', 'age', 'job')}
    data.update({'photos-TOTAL_FORMS': len(rows), 'photos-INITIAL_FORMS': sum('id' in row for row in rows)})
    for i, row in enumerate(rows):
        data.update({f'photos-{i}-{k}': v for k, v in {'presentation': item.pk, 'framing': 'center', 'order': i, **row}.items()})
    return data


def api(client, item):
    return client.get(f'/get_presentation/presentation/{item.pk}/details/').json()['photos']


def upload(name='a.jpg', **options):
    return SimpleUploadedFile(name, photo(**options))


def test_admin_adds_orders_replaces_and_removes_photos(admin, anonymous, items):
    item = items['presentation']
    assert api(anonymous, item) == []

    rows = [{'image': upload('b.jpg'), 'order': 2, 'framing': 'top'}, {'image': upload('a.png', fmt='PNG'), 'order': 1}]
    assert admin.post(URL.format(item.pk), form(item, *rows)).status_code == 302
    first, second = PresentationPhoto.objects.all()
    assert [p['framing'] for p in api(anonymous, item)] == ['center', 'top']
    assert api(anonymous, item)[0]['image'] == f'http://testserver{first.image.url}'
    assert anonymous.get(first.image.url)['Content-Type'] == 'image/jpeg'

    # Remplacer la première, retirer la seconde : les anciens fichiers disparaissent.
    old_files = [Path(first.image.path), Path(second.image.path)]
    rows = [{'id': first.pk, 'image': upload('c.jpg')}, {'id': second.pk, 'DELETE': 'on'}]
    assert admin.post(URL.format(item.pk), form(item, *rows)).status_code == 302
    assert len(api(anonymous, item)) == 1
    assert not any(path.exists() for path in old_files)
    first.refresh_from_db()
    assert Path(first.image.path).exists()

    # Enregistrer sans rien changer ne retraite pas la photo.
    name = first.image.name
    assert admin.post(URL.format(item.pk), form(item, {'id': first.pk})).status_code == 302
    first.refresh_from_db()
    assert first.image.name == name


def test_photo_is_reduced_upright_and_without_metadata(items):
    exif = Image.Exif()
    exif[0x0112] = 6  # photo prise à la verticale
    exif[0x010F] = 'Appareil'
    item = PresentationPhoto.objects.create(presentation=items['presentation'], image=upload(exif=exif))
    with Image.open(item.image.path) as image:
        assert image.size == (2400, 3200)
        assert not image.getexif()


@pytest.mark.parametrize('name,content', [('faux.jpg', b'pas une photo'), ('page.html', b'<script>'), ('gros.png', None)])
def test_bad_photo_is_refused(name, content, admin, items):
    item = items['presentation']
    content = content or photo((2, 2)) + b'0' * (25 * 1024 * 1024)
    response = admin.post(URL.format(item.pk), form(item, {'image': SimpleUploadedFile(name, content)}))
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
def test_cutout_keeps_only_the_shape(mode, admin, anonymous, items):
    item = items['presentation']
    row = {'image': upload(), 'cutout_middle': cutout(mode=mode)}
    assert admin.post(URL.format(item.pk), form(item, row)).status_code == 302
    saved = PresentationPhoto.objects.get()
    with Image.open(saved.cutout_middle.path) as image:
        assert image.mode == 'LA'
        assert (image.getpixel((5, 5))[1], image.getpixel((5, 320))[1]) == (0, 255)
    result = api(anonymous, item)[0]
    assert result['cutout_middle'].endswith('.png') and result['cutout_front'] is None

    # La découpe peut être retirée seule, avec son fichier.
    path = Path(saved.cutout_middle.path)
    assert admin.post(URL.format(item.pk), form(item, {'id': saved.pk, 'cutout_middle-clear': 'on'})).status_code == 302
    assert api(anonymous, item)[0]['cutout_middle'] is None
    assert not path.exists()


def test_cutout_must_match_the_photo(admin, items):
    item = items['presentation']
    response = admin.post(URL.format(item.pk), form(item, {'image': upload(), 'cutout_front': cutout((400, 400))}))
    assert response.status_code == 200
    assert 'mêmes proportions' in response.content.decode()
    assert not PresentationPhoto.objects.exists()


def test_three_photos_at_most(admin, items):
    item = items['presentation']
    rows = [{'image': upload(size=(40, 30))} for _ in range(4)]
    admin.post(URL.format(item.pk), form(item, *rows))
    assert PresentationPhoto.objects.count() <= 3
