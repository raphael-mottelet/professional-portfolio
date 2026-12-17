"""Captcha, protection contre les robots, mesure du trafic."""
import hashlib
from datetime import timedelta

import pytest
from axes.models import AccessAttempt
from django.contrib.admin.models import LogEntry
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from ai_agent_app.models import AgentQuestion
from visitors_app import captcha, logs
from visitors_app.logs import LOGS
from visitors_app.models import BlockedAddress, TrafficEvent

from .conftest import BROWSER, PREFIXES

LIST = PREFIXES['projects'] + '/list/'
pytestmark = pytest.mark.django_db


def solve(client, monkeypatch, wait=3, **extra):
    challenge = client.get('/captcha/challenge/').json()
    number = next(n for n in range(challenge['max']) if hashlib.sha256(f"{challenge['salt']}{n}".encode()).hexdigest() == challenge['target'])
    now = captcha.time.time()
    monkeypatch.setattr(captcha.time, 'time', lambda: now + wait)
    return {**challenge, 'number': number, **extra}


def test_captcha_gives_a_pass_once(anonymous, monkeypatch):
    answer = solve(anonymous, monkeypatch)
    response = anonymous.post('/captcha/verify/', answer, format='json')
    assert response.status_code == 200 and response.json()['pass']
    assert anonymous.post('/captcha/verify/', answer, format='json').status_code == 400


@pytest.mark.parametrize('change', [
    {'number': -1}, {'number': 'x'}, {'signature': 'faux'}, {'signature': 'é'}, {'website': 'http://spam'}, {'automated': True}, {'salt': 'a.b'}, {'salt': None}])
def test_captcha_refuses_a_bad_answer(anonymous, monkeypatch, change):
    assert anonymous.post('/captcha/verify/', solve(anonymous, monkeypatch, **change), format='json').status_code == 400


@pytest.mark.parametrize('wait', [0, 10_000])
def test_captcha_refuses_too_fast_or_too_late(anonymous, monkeypatch, wait):
    monkeypatch.setattr(captcha, 'MIN_SECONDS', 2)
    assert anonymous.post('/captcha/verify/', solve(anonymous, monkeypatch, wait), format='json').status_code == 400


def test_pass_is_tied_to_address_and_browser(visitor, anonymous):
    assert visitor.post('/agent/ask/', {'question': 'Bonjour'}, format='json').status_code == 200
    assert visitor.post('/agent/ask/', {'question': 'Bonjour'}, format='json', REMOTE_ADDR='9.9.9.9').status_code == 403
    assert visitor.post('/agent/ask/', {'question': 'Bonjour'}, format='json', HTTP_USER_AGENT=BROWSER['HTTP_USER_AGENT'] + ' X').status_code == 403


@pytest.mark.parametrize('agent', ['', 'curl/8.5', 'python-requests/2.32.3 (Linux x86_64)', 'Mozilla/5.0 (compatible; GPTBot/1.2; +https://openai.com/gptbot)', 'Mozilla/5.0 HeadlessChrome/143.0 Safari/537.36'])
def test_robots_are_refused_and_counted(agent):
    client = APIClient(**{**BROWSER, 'HTTP_USER_AGENT': agent})
    for _ in range(3):
        assert client.get(LIST).status_code == 403
    assert TrafficEvent.objects.filter(kind='robot').count() == 1


def test_api_is_reserved_to_the_site():
    assert APIClient(HTTP_USER_AGENT=BROWSER['HTTP_USER_AGENT']).get(LIST).status_code == 403
    assert APIClient(**{**BROWSER, 'HTTP_ORIGIN': 'https://copie.example'}).get(LIST).status_code == 403


def test_search_engines_health_and_admin_are_not_blocked(admin, client):
    google = {**BROWSER, 'HTTP_USER_AGENT': 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'}
    assert APIClient(**google).get(LIST).status_code == 200
    assert client.get('/health/').status_code == 200
    assert client.get('/robots.txt').status_code == 200
    assert admin.get(LIST).status_code == 200


def test_too_many_requests_ask_for_the_captcha(anonymous, settings, monkeypatch):
    settings.CONTENT_REQUESTS_PER_MINUTE = 3
    assert [anonymous.get(LIST).status_code for _ in range(4)] == [200, 200, 200, 403]
    assert anonymous.get(LIST).json()['code'] == 'captcha'
    token = anonymous.post('/captcha/verify/', solve(anonymous, monkeypatch), format='json').json()['pass']
    # Le site charge son contenu sans laissez-passer : réussir le captcha suffit.
    assert [anonymous.get(LIST).status_code for _ in range(4)] == [200, 200, 200, 403]
    assert anonymous.get(LIST, HTTP_X_CAPTCHA_PASS=token).status_code == 200


def test_trap_blocks_until_the_captcha(anonymous, monkeypatch):
    anonymous.get('/trap/')
    assert anonymous.get(LIST).json()['code'] == 'captcha'
    anonymous.post('/captcha/verify/', solve(anonymous, monkeypatch), format='json')
    assert anonymous.get(LIST).status_code == 200


def test_manual_block_cannot_be_lifted(visitor):
    BlockedAddress.objects.create(ip='127.0.0.1')
    assert visitor.get(LIST).json()['code'] == 'blocked'
    assert visitor.post('/agent/ask/', {'question': 'Bonjour'}, format='json').status_code == 403


def test_forwarded_address_is_only_read_behind_our_proxy(anonymous, settings):
    event = {'events': [{'kind': 'view', 'path': '/'}]}
    anonymous.post('/visits/', event, format='json', HTTP_X_FORWARDED_FOR='1.2.3.4')
    settings.TRUSTED_PROXIES = 1
    anonymous.post('/visits/', event, format='json', HTTP_X_FORWARDED_FOR='6.6.6.6, 1.2.3.4')
    assert list(TrafficEvent.objects.order_by('id').values_list('ip', flat=True)) == ['127.0.0.1', '1.2.3.4']


def test_visits_are_recorded(anonymous):
    response = anonymous.post('/visits/', {'events': [
        {'kind': 'view', 'path': '/', 'referrer': 'https://www.linkedin.com/in/x?secret=1'},
        {'kind': 'click', 'path': '/', 'element': ' Github\n ', 'category': 'social'}]}, format='json')
    assert response.status_code == 204
    view, click = TrafficEvent.objects.order_by('id')
    assert (view.referrer, view.device) == ('www.linkedin.com', 'Chrome, Windows')
    assert (click.element, click.category) == ('Github', 'social')


@pytest.mark.parametrize('data', [[], {}, {'events': 'x'}, {'events': ['x']}, {'events': [{'kind': 'robot'}]}, {'events': [{'kind': 'view'}] * 21}])
def test_bad_visits_are_refused(anonymous, data):
    assert anonymous.post('/visits/', data, format='json').status_code == 400
    assert not TrafficEvent.objects.exists()


@pytest.fixture
def old_logs(settings, django_user_model):
    """Dans chaque journal : une ligne trop vieille, et une autre qui a presque trois mois."""
    user = django_user_model.objects.create(username='x')
    values = {TrafficEvent: {'kind': 'view', 'path': '/', 'ip': '1.1.1.1'}, AgentQuestion: {'outcome': 'refused'}, LogEntry: {'user': user, 'action_flag': 1}}
    extra = {AccessAttempt: {'failures_since_start': 1}}
    for model, field in LOGS:
        for i, age in enumerate((settings.LOG_RETENTION_DAYS + 1, 89)):
            # Les essais de connexion sont uniques par compte.
            item = model.objects.create(**values.get(model, {'username': f'u{i}', 'ip_address': '1.1.1.1', **extra.get(model, {})}))
            model.objects.filter(pk=item.pk).update(**{field: timezone.now() - timedelta(days=age)})
    BlockedAddress.objects.create(ip='2.2.2.2', until=timezone.now() - timedelta(days=1))
    BlockedAddress.objects.create(ip='3.3.3.3', created=timezone.now() - timedelta(days=400))


def counts():
    return [model.objects.count() for model, _ in LOGS]


def test_only_old_logs_are_deleted(old_logs, capsys):
    call_command('purge_logs')
    assert counts() == [1] * len(LOGS)
    assert capsys.readouterr().out.count(': 1 ligne(s)') == len(LOGS)
    # Un blocage décidé à la main n'est pas un journal.
    assert list(BlockedAddress.objects.values_list('ip', flat=True)) == ['3.3.3.3']


def test_logs_are_cleaned_once_a_day_without_visitors(old_logs, client):
    cache.delete('logs-purged')
    client.get('/health/')
    assert counts() == [1] * len(LOGS)
    TrafficEvent.objects.update(created=timezone.now() - timedelta(days=400))
    client.get('/health/')
    assert TrafficEvent.objects.count() == 1
    cache.delete('logs-purged')
    client.get('/health/')
    assert TrafficEvent.objects.count() == 0


def test_failed_cleaning_does_not_break_the_site(client, monkeypatch):
    def fail():
        raise RuntimeError
    monkeypatch.setattr(logs, 'purge_logs', fail)
    cache.delete('logs-purged')
    assert client.get('/health/').status_code == 200


DASHBOARD = '/admin/visitors_app/trafficdashboard/'


def test_dashboard(admin):
    for element in ('Github', 'Github', '<script>alert(1)</script>'):
        TrafficEvent.objects.create(kind='click', path='/', element=element, ip='1.1.1.1')
    for days in (1, 7, 30, 90, 'x'):
        response = admin.get(DASHBOARD, {'jours': days})
        assert response.status_code == 200
    page = response.content.decode()
    assert '1.1.1.1' in page and 'Github' in page and '<script>alert' not in page


def test_block_from_the_dashboard(admin):
    for ip in ('1.1.1.1', '127.0.0.1'):
        TrafficEvent.objects.create(kind='view', path='/', ip=ip)
        assert admin.post(DASHBOARD + 'bloquer/', {'ip': ip, 'jours': 30}).status_code == 302
    admin.post(DASHBOARD + 'bloquer/', {'ip': 'pas une adresse'})
    # Jamais sa propre adresse.
    assert list(BlockedAddress.objects.values_list('ip', flat=True)) == ['1.1.1.1']


def test_dashboard_is_private(anonymous):
    assert anonymous.get(DASHBOARD).status_code == 302
    assert anonymous.post(DASHBOARD + 'bloquer/', {'ip': '1.1.1.1'}).status_code == 302
