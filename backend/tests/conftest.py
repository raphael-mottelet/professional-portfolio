import io

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from PIL import Image
from rest_framework.test import APIClient

from professional_portfolio_app.models import Education, Experience, Presentation, Project, SocialLink

PREFIXES = {
    'presentation': '/get_presentation/presentation',
    'experience': '/get_experience/experience',
    'education': '/get_education/education',
    'projects': '/get_projects/projects',
    'social': '/get_social-links/social-links',
}


@pytest.fixture(autouse=True)
def clean_cache():
    cache.clear()
    # Nettoyage quotidien des journaux déjà fait : il n'ajoute pas de requêtes aux tests.
    cache.set('logs-purged', True)


# Un vrai navigateur, sur le site.
BROWSER = {
    'HTTP_ORIGIN': 'http://localhost:3000',
    'HTTP_USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0 Safari/537.36',
}


@pytest.fixture
def anonymous():
    return APIClient(**BROWSER)


@pytest.fixture
def admin(db):
    user = get_user_model().objects.create_superuser('patron', 'patron@example.com', 'mot-de-passe-de-test')
    client = APIClient()
    client.force_login(user, backend='django.contrib.auth.backends.ModelBackend')
    return client


@pytest.fixture
def png():
    buffer = io.BytesIO()
    Image.new('RGB', (2, 2), 'red').save(buffer, 'PNG')
    return buffer.getvalue()


@pytest.fixture
def items(db):
    return {
        'presentation': Presentation.objects.create(image='p.png', title='Bonjour', description='Texte', firstname='R', name='M', age='27', job='Dev'),
        'experience': Experience.objects.create(date='2024-05-02', imageSrc='e.png', title='Web', location='Paris', description='Mission'),
        'education': Education.objects.create(date='2016', title='BTS', level='BAC+2', location='Compiègne', description='SIO', status='terminated'),
        'projects': Project.objects.create(name='Jeu', techs='Python', description='Petit jeu', github='https://github.com/x/y'),
        'social': SocialLink.objects.create(name='Github', link='https://github.com/x', iconSrc='github.svg'),
    }


@pytest.fixture
def visitor(anonymous):
    """Un visiteur qui a réussi le captcha."""
    from visitors_app import captcha
    token = captcha.signing.dumps(captcha._visitor('127.0.0.1', BROWSER['HTTP_USER_AGENT']), salt='captcha-pass')
    anonymous.credentials(HTTP_X_CAPTCHA_PASS=token)
    return anonymous
