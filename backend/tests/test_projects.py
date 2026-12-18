"""Page des projets : étiquettes, description détaillée et galerie."""
from importlib import import_module
from pathlib import Path

import pytest
from django.apps import apps
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from professional_portfolio_app.models import Project, ProjectImage, Technology

from .test_photos import photo

URL = '/admin/professional_portfolio_app/project/{}/change/'


def form(item, *rows, **values):
    data = {'name': item.name, 'description': item.description, 'details': '', 'techs': item.techs, 'github': item.github,
            'technologies': [t.pk for t in item.technologies.all()], **values}
    data.update({'gallery-TOTAL_FORMS': len(rows), 'gallery-INITIAL_FORMS': sum('id' in row for row in rows)})
    for i, row in enumerate(rows):
        data.update({f'gallery-{i}-{k}': v for k, v in {'project': item.pk, 'kind': 'preview', 'caption': '', 'order': i, **row}.items()})
    return data


def api(client, item):
    return client.get(f'/get_projects/projects/{item.pk}/details/').json()


@pytest.fixture
def project(items):
    return items['projects']


def save(admin, item, *rows, **values):
    item.refresh_from_db()
    response = admin.post(URL.format(item.pk), form(item, *rows, **values))
    assert response.status_code == 302, response.context['errors']


def test_tags_from_the_quick_field(admin, anonymous, project):
    Technology.objects.create(name='Docker')
    save(admin, project, techs='Python, docker , , React JS,Python')
    assert api(anonymous, project)['technologies'] == ['Docker', 'Python', 'React JS']
    assert api(anonymous, project)['techs'] == 'Docker, Python, React JS'
    assert Technology.objects.count() == 3


def test_tags_from_the_list(admin, anonymous, project):
    save(admin, project, techs='Python, Docker')
    git = Technology.objects.create(name='Git', order=1)
    python = Technology.objects.get(name='Python')
    save(admin, project, technologies=[git.pk, python.pk])
    assert api(anonymous, project)['technologies'] == ['Git', 'Python']
    assert api(anonymous, project)['techs'] == 'Git, Python'
    # Les deux à la fois : rien de ce qui vient d'être ajouté n'est perdu.
    docker = Technology.objects.get(name='Docker')
    save(admin, project, techs='Git, Rust', technologies=[git.pk, docker.pk])
    assert api(anonymous, project)['technologies'] == ['Git', 'Docker', 'Rust']


def test_many_tags_fit_in_the_text(admin, project):
    save(admin, project, techs=', '.join(f'Technologie {i}' for i in range(30)))
    project.refresh_from_db()
    assert project.technologies.count() == 30 and len(project.techs) <= 500


def test_tags_follow_the_api(admin, anonymous):
    created = admin.post('/get_projects/projects/create/', {'name': 'T', 'techs': 'Go, Rust'}, format='json').json()
    assert created['technologies'] == ['Go', 'Rust']
    admin.patch(f"/get_projects/projects/{created['id']}/update/", {'name': 'U'}, format='json')
    assert api(anonymous, Project.objects.get())['technologies'] == ['Go', 'Rust']


def test_existing_text_becomes_tags(items):
    Project.objects.create(name='Autre', techs='python, CSS')
    import_module('professional_portfolio_app.migrations.0025_technologies_from_text').create_technologies(apps, None)
    assert [[t.name for t in p.technologies.all()] for p in Project.objects.order_by('id')] == [['Python'], ['CSS', 'Python']]


def test_gallery(admin, anonymous, project):
    rows = [
        {'image': SimpleUploadedFile('b.jpg', photo()), 'order': 2},
        {'image': SimpleUploadedFile('a.png', photo(size=(800, 400), fmt='PNG')), 'order': 1, 'kind': 'diagram', 'caption': 'Schéma de la base'},
    ]
    save(admin, project, *rows, details='Contexte du projet')
    data = api(anonymous, project)
    first, second = data['gallery']
    assert data['details'] == 'Contexte du projet'
    assert (first['kind'], first['caption'], first['width'], first['height']) == ('diagram', 'Schéma de la base', 800, 400)
    assert (second['width'], second['height']) == (2400, 1800)
    assert first['translations']['fr'] == {'caption': 'Schéma de la base'}
    response = anonymous.get(first['image'])
    assert response['Content-Type'] == 'image/webp' and 'attachment' not in response.get('Content-Disposition', '')

    # Remplacer, retirer, supprimer : aucun fichier ne reste sur le disque.
    old = [Path(i.image.path) for i in ProjectImage.objects.all()]
    ids = [i.pk for i in ProjectImage.objects.all()]
    save(admin, project, {'id': ids[0], 'image': SimpleUploadedFile('c.png', photo(size=(10, 10), fmt='PNG'))}, {'id': ids[1], 'DELETE': 'on'})
    assert not any(path.exists() for path in old)
    last = Path(ProjectImage.objects.get().image.path)
    assert last.exists()
    project.delete()
    assert not last.exists()


def test_drawings_stay_sharp(admin, project):
    """Un diagramme en PNG garde ses couleurs exactes."""
    save(admin, project, {'image': SimpleUploadedFile('a.png', photo(size=(50, 50), color=(12, 200, 77), fmt='PNG'))})
    with Image.open(ProjectImage.objects.get().image.path) as image:
        assert image.convert('RGB').getpixel((25, 25)) == (12, 200, 77)


def test_bad_gallery_file_is_refused(admin, project):
    response = admin.post(URL.format(project.pk), form(project, {'image': SimpleUploadedFile('a.png', b'<script>')}))
    assert response.status_code == 200 and not ProjectImage.objects.exists()


def test_gallery_watermark_is_optional(admin, project):
    rows = [{'image': SimpleUploadedFile(f'{i}.png', photo(size=(800, 500), fmt='PNG')), **({'watermark': 'on'} if i else {})} for i in range(2)]
    save(admin, project, *rows)
    for item in ProjectImage.objects.all():
        with Image.open(item.image.path) as image:
            assert (len(image.convert('RGB').getcolors(1 << 20)) > 1) == item.watermark


def test_filter_boxes(admin, anonymous, project):
    """Les cases cochées dans l'administration arrivent dans l'API, décochées par défaut."""
    assert {k: api(anonymous, project)[k] for k in ('deployed', 'git_repo', 'personal', 'company')} == dict.fromkeys(('deployed', 'git_repo', 'personal', 'company'), False)
    save(admin, project, deployed='on', company='on')
    assert {k: api(anonymous, project)[k] for k in ('deployed', 'git_repo', 'personal', 'company')} == {'deployed': True, 'git_repo': False, 'personal': False, 'company': True}
    assert anonymous.get(f'/get_projects/projects/list/').json()[0]['deployed'] is True


def test_filter_boxes_in_the_list(admin, project):
    response = admin.get('/admin/professional_portfolio_app/project/')
    assert response.status_code == 200 and 'git_repo' in response.content.decode()


@pytest.mark.django_db
def test_experiences_from_most_recent(anonymous):
    from datetime import date
    from professional_portfolio_app.models import Experience
    Experience.objects.all().delete()
    for title, day in (('Ancienne', date(2020, 1, 1)), ('Récente', date(2025, 6, 1)), ('Milieu', date(2023, 3, 1))):
        Experience.objects.create(title=title, date=day, description='x')
    titles = [item['title'] for item in anonymous.get('/get_projects/experience/list/').json()]
    assert titles == ['Récente', 'Milieu', 'Ancienne']
