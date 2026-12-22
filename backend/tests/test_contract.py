"""Fige le contrat de l'API : ces tests passaient déjà sur l'ancien backend."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from .conftest import PREFIXES

FIELDS = {
    'presentation': ['id', 'image', 'title', 'description', 'firstname', 'name', 'age', 'job', 'cv', 'cv_en', 'photos', 'translations'],
    'experience': ['id', 'date', 'imageSrc', 'title', 'location', 'description', 'status', 'translations'],
    'education': ['id', 'date', 'imageSrc', 'title', 'level', 'location', 'status', 'description', 'translations'],
    'projects': ['id', 'name', 'imageSrc', 'techs', 'github', 'description', 'details', 'technologies', 'gallery', 'deployed', 'git_repo', 'personal', 'company', 'translations'],
    'social': ['id', 'iconSrc', 'name', 'link'],
}
# Corps envoyés par le CRUD du front.
BODIES = {
    'presentation': {'title': 'T', 'description': 'D'},
    'experience': {'title': 'T', 'description': 'D', 'status': 'ongoing', 'date': '2024-01-02', 'location': 'L'},
    'education': {'title': 'T', 'description': 'D', 'date': '2024-01-02', 'level': 'N', 'location': 'L', 'status': 'ongoing'},
    'projects': {'name': 'T', 'description': 'D', 'techs': 'X', 'github': 'https://a.fr'},
    'social': {'name': 'T', 'link': 'https://a.fr'},
}
names = pytest.mark.parametrize('name', PREFIXES)


@names
def test_list_without_slash_redirects(name, anonymous, items):
    response = anonymous.get(f'{PREFIXES[name]}/list')
    assert response.status_code == 301
    assert response['Location'] == f'{PREFIXES[name]}/list/'


@names
def test_list_is_public(name, anonymous, items):
    response = anonymous.get(f'{PREFIXES[name]}/list/')
    assert response.status_code == 200
    assert response['Content-Type'] == 'application/json'
    assert isinstance(response.json(), list)
    assert list(response.json()[0]) == FIELDS[name]


@names
def test_empty_list(name, anonymous, db):
    assert anonymous.get(f'{PREFIXES[name]}/list/').json() == []


@names
def test_details_are_public(name, anonymous, items):
    response = anonymous.get(f'{PREFIXES[name]}/{items[name].pk}/details/')
    assert response.status_code == 200
    assert list(response.json()) == FIELDS[name]


@names
def test_missing_item(name, admin, items):
    base = PREFIXES[name]
    assert admin.get(f'{base}/9999/details/').status_code == 404
    assert admin.put(f'{base}/9999/update/', BODIES[name], format='json').status_code == 404
    assert admin.delete(f'{base}/9999/destroy/').status_code == 404
    assert admin.get(f'{base}/abc/details/').status_code == 404


@names
@pytest.mark.parametrize('fmt', ['json', 'multipart'])
def test_create_update_destroy(name, fmt, admin):
    base = PREFIXES[name]
    created = admin.post(f'{base}/create/', BODIES[name], format=fmt)
    assert created.status_code == 201
    assert list(created.json()) == FIELDS[name]
    for key, value in BODIES[name].items():
        assert created.json()[key] == value
    pk = created.json()['id']
    key = 'name' if name in ('projects', 'social') else 'title'
    updated = admin.put(f'{base}/{pk}/update/', {key: 'Modifié'}, format=fmt)
    assert updated.status_code == 200
    assert updated.json()[key] == 'Modifié'
    deleted = admin.delete(f'{base}/{pk}/destroy/')
    assert (deleted.status_code, deleted.content) == (204, b'')
    assert admin.get(f'{base}/{pk}/details/').status_code == 404


@pytest.mark.parametrize('name,body,field', [
    ('experience', {'title': 'T', 'date': 'demain'}, 'date'),
    ('experience', {'title': 'T', 'date': '2024-01-02', 'status': 'x'}, 'status'),
    ('education', {'title': 'T' * 256}, 'title'),
    ('projects', {'name': 'T', 'github': 'javascript:alert(1)'}, 'github'),
    ('social', {'name': 'T', 'link': 'pas une url'}, 'link'),
    ('presentation', {'title': ''}, 'title'),
])
def test_invalid_input(name, body, field, admin):
    response = admin.post(f'{PREFIXES[name]}/create/', body, format='json')
    assert response.status_code == 400
    assert list(response.json()) == [field]


def test_image_upload(admin, png):
    body = {'name': 'T', 'imageSrc': SimpleUploadedFile('a.png', png, 'image/png')}
    response = admin.post('/get_projects/projects/create/', body, format='multipart')
    assert response.status_code == 201
    assert response.json()['imageSrc'].startswith('http://testserver/media/project_images/a')


def test_fake_image_is_refused(admin):
    body = {'name': 'T', 'imageSrc': SimpleUploadedFile('a.png', b'<html>', 'image/png')}
    assert admin.post('/get_projects/projects/create/', body, format='multipart').status_code == 400


def test_every_prefix_keeps_every_route(anonymous, items):
    assert anonymous.get('/get_projects/presentation/list/').status_code == 200
    assert anonymous.get('/get_social-links/education/list/').status_code == 200


def test_root_redirects_to_front(anonymous):
    response = anonymous.get('/')
    assert (response.status_code, response['Location']) == (302, 'http://localhost:3000')


def test_cors_allows_local_front(anonymous, items):
    response = anonymous.get('/get_projects/projects/list/', HTTP_ORIGIN='http://localhost:3000')
    assert response['Access-Control-Allow-Origin'] == 'http://localhost:3000'
    response = anonymous.get('/get_projects/projects/list/', HTTP_ORIGIN='https://evil.example')
    assert 'Access-Control-Allow-Origin' not in response
