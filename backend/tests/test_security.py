"""Un test de non-régression par vulnérabilité corrigée."""
import subprocess
import sys
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client
from rest_framework.test import APIClient
from rest_framework.throttling import AnonRateThrottle

from professional_portfolio_app.models import SocialLink

from .conftest import BROWSER, PREFIXES

names = pytest.mark.parametrize('name', PREFIXES)
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'


def assert_cannot_write(client, name, item):
    base = PREFIXES[name]
    count = type(item).objects.count()
    assert client.post(f'{base}/create/', {'title': 'x', 'name': 'x'}, format='json').status_code == 403
    assert client.put(f'{base}/{item.pk}/update/', {'title': 'x', 'name': 'x'}, format='json').status_code == 403
    assert client.patch(f'{base}/{item.pk}/update/', {'title': 'x', 'name': 'x'}, format='json').status_code == 403
    assert client.delete(f'{base}/{item.pk}/destroy/').status_code == 403
    assert type(item).objects.count() == count


# --- Écriture réservée à l'administrateur

@names
def test_anonymous_cannot_write(name, anonymous, items):
    assert_cannot_write(anonymous, name, items[name])


@names
def test_non_admin_cannot_write(name, items):
    client = APIClient(**BROWSER)
    user = get_user_model().objects.create_user('visiteur', password='mot-de-passe-de-test')
    client.force_login(user, backend='django.contrib.auth.backends.ModelBackend')
    assert_cannot_write(client, name, items[name])


def test_basic_auth_is_not_accepted(anonymous, admin, items):
    anonymous.credentials(HTTP_AUTHORIZATION='Basic cGF0cm9uOm1vdC1kZS1wYXNzZS1kZS10ZXN0')
    assert_cannot_write(anonymous, 'projects', items['projects'])


def test_admin_write_requires_csrf_token(admin, items):
    client = APIClient(enforce_csrf_checks=True, **BROWSER)
    client.cookies = admin.cookies
    assert_cannot_write(client, 'projects', items['projects'])


# --- Fichiers envoyés

@pytest.mark.parametrize('filename', ['page.html', 'script.js', 'icone.svg.html', 'sans_extension'])
def test_icon_must_be_an_image(filename, admin):
    body = {'name': 'x', 'iconSrc': SimpleUploadedFile(filename, b'<script>alert(1)</script>')}
    response = admin.post('/get_social-links/social-links/create/', body, format='multipart')
    assert response.status_code == 400
    assert list(response.json()) == ['iconSrc']


def test_svg_cannot_run_scripts(admin, anonymous):
    body = {'name': 'x', 'iconSrc': SimpleUploadedFile('icone.svg', SVG, 'image/svg+xml')}
    url = admin.post('/get_social-links/social-links/create/', body, format='multipart').json()['iconSrc']
    response = anonymous.get(url)
    assert response.status_code == 200
    assert response['Content-Type'] == 'image/svg+xml'
    assert 'sandbox' in response['Content-Security-Policy']
    assert "default-src 'none'" in response['Content-Security-Policy']


def test_existing_html_media_is_downloaded_not_displayed(anonymous, settings, db):
    Path(settings.MEDIA_ROOT, 'ancien.html').write_text('<script>alert(1)</script>')
    response = anonymous.get('/media/ancien.html')
    assert response['Content-Disposition'] == 'attachment'
    assert 'sandbox' in response['Content-Security-Policy']


@pytest.mark.parametrize('path', ['../backend/settings.py', '%2e%2e/backend/settings.py', '..%2f..%2f.env', ''])
def test_media_cannot_leave_its_folder(path, anonymous, db):
    assert anonymous.get(f'/media/{path}').status_code in (400, 404)


def test_upload_size_is_limited(admin, png):
    heavy = png + b'0' * (5 * 1024 * 1024)
    icon = {'name': 'x', 'iconSrc': SimpleUploadedFile('a.png', heavy)}
    image = {'name': 'x', 'imageSrc': SimpleUploadedFile('a.png', heavy)}
    assert admin.post('/get_social-links/social-links/create/', icon, format='multipart').status_code == 400
    assert admin.post('/get_projects/projects/create/', image, format='multipart').status_code == 400


def test_link_without_icon_can_still_be_edited(admin, db):
    link = SocialLink.objects.create(name='x', link='https://a.fr')
    link.full_clean()
    assert admin.put(f'/get_social-links/social-links/{link.pk}/update/', {'name': 'y'}, format='json').status_code == 200


# --- Erreurs et configuration

def test_experience_without_date_is_a_client_error(admin):
    response = admin.post('/get_experience/experience/create/', {'title': 'x'}, format='json')
    assert response.status_code == 400
    assert response.json() == {'date': ['This field is required.']}


def test_errors_do_not_expose_internals(anonymous, db):
    response = anonymous.get('/nimporte', HTTP_ACCEPT='text/html')
    assert response.status_code == 404
    assert b'URLconf' not in response.content


def test_browsable_api_is_disabled(anonymous, items):
    response = anonymous.get('/get_projects/projects/list/', HTTP_ACCEPT='text/html,*/*')
    assert response['Content-Type'] == 'application/json'


def test_secret_key_is_required():
    code = "import os; os.environ.pop('DJANGO_SECRET_KEY', None); import backend.settings"
    result = subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).parent.parent, capture_output=True, text=True)
    assert result.returncode != 0
    assert 'DJANGO_SECRET_KEY' in result.stderr


def test_secure_defaults():
    code = (
        "import os; os.environ.pop('DJANGO_DEBUG', None); os.environ.pop('DJANGO_HTTPS', None);"
        "os.environ['DJANGO_SECRET_KEY'] = 'x'; import backend.settings as s;"
        "assert not s.DEBUG and s.SESSION_COOKIE_SECURE and s.CSRF_COOKIE_SECURE and not s.CORS_ALLOW_CREDENTIALS;"
        "assert all(o.startswith('https://') or o == 'http://localhost:3000' for o in s.CORS_ALLOWED_ORIGINS)"
    )
    subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).parent.parent, check=True)


# --- Limites

def test_admin_login_is_locked_after_five_failures(db):
    get_user_model().objects.create_superuser('patron', 'patron@example.com', 'mot-de-passe-de-test')
    client = Client()
    codes = [client.post('/admin/login/', {'username': 'patron', 'password': f'faux{i}'}).status_code for i in range(5)]
    assert codes == [200, 200, 200, 200, 429]
    good = {'username': 'patron', 'password': 'mot-de-passe-de-test'}
    assert client.post('/admin/login/', good).status_code == 429


def test_admin_login_still_works(db):
    get_user_model().objects.create_superuser('patron', 'patron@example.com', 'mot-de-passe-de-test')
    client = Client()
    client.post('/admin/login/', {'username': 'patron', 'password': 'faux'})
    response = client.post('/admin/login/?next=/admin/', {'username': 'patron', 'password': 'mot-de-passe-de-test'})
    assert response.status_code == 302


def test_anonymous_requests_are_limited(anonymous, items, monkeypatch):
    monkeypatch.setattr(AnonRateThrottle, 'THROTTLE_RATES', {'anon': '3/min'})
    codes = [anonymous.get('/get_projects/projects/list/').status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_health(anonymous, db):
    response = anonymous.get('/health/')
    assert (response.status_code, response.json()) == (200, {'status': 'ok'})


def test_static_files_can_be_collected(settings, tmp_path):
    """Un paquet incompatible avec la version de Django casse cette étape, et /admin avec elle."""
    settings.STATIC_ROOT = tmp_path
    settings.STORAGES = {
        **settings.STORAGES,
        'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
    }
    call_command('collectstatic', interactive=False, verbosity=0)
    assert (tmp_path / 'staticfiles.json').exists()


@pytest.mark.parametrize('model,name', [('project', 'projects'), ('education', 'education')])
def test_item_without_image_can_be_saved_in_admin(model, name, admin, items):
    """L'admin est le seul moyen d'écrire : il doit accepter les fiches sans image."""
    item = items[name]
    data = {f.name: getattr(item, f.name) for f in item._meta.fields if f.name not in ('id', 'imageSrc')}
    data.update({'gallery-TOTAL_FORMS': 0, 'gallery-INITIAL_FORMS': 0})
    response = admin.post(f'/admin/professional_portfolio_app/{model}/{item.pk}/change/', data)
    assert response.status_code == 302


def test_ensure_superuser_creates_the_account_once(db, monkeypatch):
    monkeypatch.setenv('DJANGO_SUPERUSER_USERNAME', 'patron')
    monkeypatch.setenv('DJANGO_SUPERUSER_PASSWORD', "mot de passe'); avec \"pièges\" $x")
    call_command('ensure_superuser')
    call_command('ensure_superuser')
    user = get_user_model().objects.get()
    assert user.is_superuser and user.check_password("mot de passe'); avec \"pièges\" $x")


def test_ensure_superuser_without_password_creates_nothing(db, monkeypatch):
    monkeypatch.setenv('DJANGO_SUPERUSER_USERNAME', 'patron')
    monkeypatch.delenv('DJANGO_SUPERUSER_PASSWORD', raising=False)
    call_command('ensure_superuser')
    assert not get_user_model().objects.exists()


def test_admin_only_exists_on_its_own_host(client, db, settings):
    settings.ALLOWED_HOSTS = ['api.mottelet.dev', 'admin.mottelet.dev']
    settings.ADMIN_HOST = 'admin.mottelet.dev'
    for path in ('/admin/', '/admin', '/admin/login/'):
        assert client.get(path, headers={'host': 'api.mottelet.dev'}).status_code == 404
        assert client.get(path, headers={'host': 'admin.mottelet.dev'}).status_code in (200, 301, 302)
    # Un autre en-tête ne trompe pas ce contrôle.
    assert client.get('/admin/login/', headers={'host': 'api.mottelet.dev', 'x-forwarded-host': 'admin.mottelet.dev'}).status_code == 404
    assert client.get('/health/', headers={'host': 'api.mottelet.dev'}).status_code == 200
    # En local, rien ne change.
    settings.ADMIN_HOST = ''
    assert client.get('/admin/login/', headers={'host': 'api.mottelet.dev'}).status_code == 200
