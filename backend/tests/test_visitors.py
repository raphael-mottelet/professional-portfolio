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


# --- Carte des visiteurs et actions par adresse IP

def write_geoip(path):
    """Petite base au format de DB-IP : deux villes connues."""
    from mmdb_writer import MMDBWriter
    from netaddr import IPSet
    writer = MMDBWriter(ip_version=6, ipv4_compatible=True, database_type='DBIP-City-Lite')
    writer.insert_network(IPSet(['81.0.0.0/16']), {
        'city': {'names': {'en': 'Paris', 'fr': 'Paris'}}, 'country': {'names': {'en': 'France', 'fr': 'France'}},
        'location': {'latitude': 48.8566, 'longitude': 2.3522}})
    writer.insert_network(IPSet(['8.8.8.0/24']), {
        'city': {'names': {'en': 'Mountain View'}}, 'country': {'names': {'en': 'United States', 'fr': 'États-Unis'}},
        'location': {'latitude': 37.386, 'longitude': -122.0838}})
    writer.to_db_file(str(path))


@pytest.fixture
def geoip(settings, tmp_path):
    from visitors_app import geo
    settings.GEOIP_DIR = str(tmp_path)
    write_geoip(tmp_path / geo.FILENAME)
    geo._open.cache_clear()
    yield geo
    geo._open.cache_clear()


def test_locate_reads_the_local_database(geoip):
    assert geoip.locate('81.0.12.34') == {'city': 'Paris', 'country': 'France', 'lat': pytest.approx(48.8566), 'lon': pytest.approx(2.3522)}
    assert geoip.describe(geoip.locate('8.8.8.8')) == 'Mountain View, États-Unis'
    # VPN, réseau local, adresse inconnue ou invalide : pas de position.
    for ip in ('10.8.0.2', '127.0.0.1', '192.168.1.4', '9.9.9.9', 'pas une adresse', '::1'):
        assert geoip.locate(ip) is None


def test_locate_without_database(settings, tmp_path):
    from visitors_app import geo
    settings.GEOIP_DIR = str(tmp_path)
    assert not geo.is_available() and geo.locate('81.0.12.34') is None


def test_dashboard_map(admin, geoip):
    for ip in ('81.0.1.1', '81.0.2.2', '81.0.2.2', '8.8.8.8', '10.8.0.2'):
        TrafficEvent.objects.create(kind='view', path='/', ip=ip)
    response = admin.get(DASHBOARD, {'jours': 7})
    world = response.context['map']
    assert not world['missing'] and world['located'] == 3 and world['unlocated'] == 1
    paris = world['points'][0]
    assert (paris['label'], paris['ips'], paris['total']) == ('Paris, France', 2, 3)
    # Projection équirectangulaire 1000 x 500.
    assert paris['x'] == pytest.approx((2.3522 + 180) / 360 * 1000, abs=0.1) and paris['y'] == pytest.approx((90 - 48.8566) / 180 * 500, abs=0.1)
    page = response.content.decode()
    assert '<svg class="monde"' in page and 'Paris, France : 2 adresses, 3 actions' in page and 'IP Geolocation by DB-IP' in page
    # Les visualisations existantes sont toujours là.
    assert 'Adresses IP, de la plus récente à la plus ancienne' in page and 'Derniers événements' in page


def test_dashboard_map_without_database(admin, settings, tmp_path):
    settings.GEOIP_DIR = str(tmp_path)
    TrafficEvent.objects.create(kind='view', path='/', ip='81.0.1.1')
    page = admin.get(DASHBOARD).content.decode()
    assert 'Base de géolocalisation absente' in page and '<svg class="monde"' not in page


def test_actions_in_order_or_by_address(admin, geoip):
    now = timezone.now()
    for minutes, ip, path in ((3, '81.0.1.1', '/a'), (2, '8.8.8.8', '/b'), (1, '81.0.1.1', '/c')):
        TrafficEvent.objects.create(kind='view', path=path, ip=ip, created=now - timedelta(minutes=minutes))
    actions = admin.get(DASHBOARD).context['actions']
    assert [(row.ip, row.path, row.place) for row in actions['rows']] == [
        ('81.0.1.1', '/c', 'Paris, France'), ('8.8.8.8', '/b', 'Mountain View, États-Unis'), ('81.0.1.1', '/a', 'Paris, France')]
    response = admin.get(DASHBOARD, {'jours': 30, 'par_ip': 1})
    groups = response.context['actions']['groups']
    assert [(g['ip'], [e.path for e in g['events']]) for g in groups] == [('81.0.1.1', ['/c', '/a']), ('8.8.8.8', ['/b'])]
    page = response.content.decode()
    # Le choix d'affichage est gardé quand on change de période.
    assert 'href="?jours=7&amp;par_ip=1"' in page and 'Classées par adresse IP' in page


def test_download_geoip(settings, tmp_path, monkeypatch):
    import gzip
    import io
    from visitors_app import geo
    from visitors_app.management.commands import download_geoip
    settings.GEOIP_DIR = str(tmp_path / 'geoip')
    source = tmp_path / 'source.mmdb'
    write_geoip(source)
    asked = []

    def fake_urlopen(request, timeout):
        asked.append(request.full_url)
        if len(asked) == 1:
            raise download_geoip.urllib.error.HTTPError(request.full_url, 404, 'absent', {}, None)
        return io.BytesIO(gzip.compress(source.read_bytes()))
    monkeypatch.setattr(download_geoip.urllib.request, 'urlopen', fake_urlopen)
    from datetime import date
    monkeypatch.setattr(download_geoip, 'date', type('D', (), {'today': staticmethod(lambda: date(2027, 1, 5))}))
    call_command('download_geoip')
    # La base du mois n'est pas encore publiée : celle du mois précédent est prise.
    assert asked == [download_geoip.URL.format(year=2027, month=1), download_geoip.URL.format(year=2026, month=12)]
    geo._open.cache_clear()
    assert geo.locate('81.0.1.1')['city'] == 'Paris'
    # Récente : pas de nouveau téléchargement.
    call_command('download_geoip')
    assert len(asked) == 2


def test_download_geoip_keeps_a_working_database(settings, tmp_path, monkeypatch):
    import gzip
    import io
    from django.core.management.base import CommandError
    from visitors_app import geo
    from visitors_app.management.commands import download_geoip
    settings.GEOIP_DIR = str(tmp_path)
    write_geoip(tmp_path / geo.FILENAME)
    before = (tmp_path / geo.FILENAME).read_bytes()
    monkeypatch.setattr(download_geoip.urllib.request, 'urlopen', lambda request, timeout: io.BytesIO(gzip.compress(b'pas une base')))
    with pytest.raises(CommandError):
        call_command('download_geoip', force=True)
    assert (tmp_path / geo.FILENAME).read_bytes() == before and not list(tmp_path.glob('*.part'))


def test_purge_visit_logs(admin):
    for ip in ('1.1.1.1', '2.2.2.2'):
        TrafficEvent.objects.create(kind='view', path='/', ip=ip)
    BlockedAddress.objects.create(ip='3.3.3.3')
    assert 'Purger les journaux de visite' in admin.get(DASHBOARD).content.decode()
    # Une page de confirmation d'abord : rien n'est effacé par un simple lien.
    page = admin.get(DASHBOARD + 'purger/')
    assert page.status_code == 200 and '2 lignes' in page.content.decode() and TrafficEvent.objects.count() == 2
    assert admin.post(DASHBOARD + 'purger/').status_code == 302
    # Les blocages ne sont pas des journaux de visite.
    assert not TrafficEvent.objects.exists() and BlockedAddress.objects.count() == 1


def test_purge_needs_the_right(client, django_user_model, anonymous):
    TrafficEvent.objects.create(kind='view', path='/', ip='1.1.1.1')
    assert anonymous.post(DASHBOARD + 'purger/').status_code == 302
    staff = django_user_model.objects.create_user('lecteur', password='x', is_staff=True)
    from django.contrib.auth.models import Permission
    staff.user_permissions.add(Permission.objects.get(codename='view_trafficdashboard'))
    client.force_login(staff)
    assert 'Purger' not in client.get(DASHBOARD).content.decode()
    assert client.post(DASHBOARD + 'purger/').status_code == 403
    assert TrafficEvent.objects.count() == 1
