"""Qui fait la requête : adresse, appareil, robot ou non."""
import re

from django.conf import settings

# Moteurs de recherche : utiles pour être trouvé, donc acceptés, mais non comptés comme visiteurs.
SEARCH_ENGINES = re.compile(r'googlebot|bingbot|duckduckbot|qwant|applebot/|ecosia', re.I)

# Outils de collecte, navigateurs pilotés et robots d'IA.
ROBOTS = re.compile(
    r'curl|wget|python|aiohttp|httpx|scrapy|go-http-client|java/|okhttp|libwww|perl|ruby|node-fetch|axios/|undici|'
    r'headless|phantomjs|selenium|playwright|puppeteer|httrack|crawler|spider|scraper|bot\b|bot/|'
    r'ccbot|anthropic|claude-web|bytespider|perplexity|meta-externalagent|diffbot|omgili|cohere-ai|'
    r'ahrefs|semrush|mj12|petalbot|dataforseo|facebookexternalhit', re.I)


def get_client_ip(request):
    """Adresse du visiteur. X-Forwarded-For n'est lu que derrière nos propres serveurs (TRUSTED_PROXIES)."""
    proxies = settings.TRUSTED_PROXIES
    forwarded = [part.strip() for part in request.META.get('HTTP_X_FORWARDED_FOR', '').split(',') if part.strip()]
    if proxies and forwarded:
        return forwarded[-min(proxies, len(forwarded))]
    return request.META.get('REMOTE_ADDR') or '0.0.0.0'


def is_search_engine(user_agent):
    return bool(SEARCH_ENGINES.search(user_agent))


def is_robot(user_agent):
    """Un navigateur se présente toujours : une identification vide ou très courte est suspecte."""
    if is_search_engine(user_agent):
        return False
    return len(user_agent) < 20 or bool(ROBOTS.search(user_agent))


def describe_device(user_agent):
    """« Chrome, Windows » : suffisant pour s'y retrouver."""
    browsers = [('Edg', 'Edge'), ('OPR', 'Opera'), ('Firefox', 'Firefox'), ('Chrome', 'Chrome'), ('CriOS', 'Chrome'), ('Safari', 'Safari')]
    systems = [('Android', 'Android'), ('iPhone', 'iPhone'), ('iPad', 'iPad'), ('Windows', 'Windows'), ('Mac OS', 'Mac'), ('Linux', 'Linux')]
    found = [next((name for mark, name in group if mark in user_agent), '') for group in (browsers, systems)]
    return ', '.join(part for part in found if part) or 'Inconnu'
