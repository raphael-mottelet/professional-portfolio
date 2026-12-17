"""Captcha local, sans service externe.

Le visiteur coche une case ; son navigateur doit alors trouver un nombre par calcul. C'est invisible pour
une personne (une seconde environ), mais coûteux pour qui veut envoyer des milliers de requêtes.
"""
import hashlib
import hmac
import secrets
import time

from django.conf import settings
from django.core import signing
from django.core.cache import cache

MAX_NUMBER = 300_000
CHALLENGE_SECONDS = 300
PASS_SECONDS = 2 * 3600
# Temps minimal entre l'affichage et la validation : une personne doit lire et cocher.
MIN_SECONDS = 1


def _sign(text):
    return hmac.new(settings.SECRET_KEY.encode(), f'captcha:{text}'.encode(), hashlib.sha256).hexdigest()


def _visitor(ip, user_agent):
    return _sign(f'{ip}|{user_agent}')[:24]


def create_challenge(ip, user_agent):
    salt = f'{secrets.token_hex(8)}.{int(time.time())}.{_visitor(ip, user_agent)}'
    target = hashlib.sha256(f'{salt}{secrets.randbelow(MAX_NUMBER)}'.encode()).hexdigest()
    return {'salt': salt, 'target': target, 'max': MAX_NUMBER, 'signature': _sign(f'{salt}{target}')}


def verify(data, ip, user_agent):
    """Renvoie un laissez-passer, ou None."""
    try:
        salt, target, signature, number = str(data['salt']), str(data['target']), str(data['signature']), int(data['number'])
        _, created, visitor = salt.split('.')
        age = time.time() - int(created)
    except (KeyError, TypeError, ValueError):
        return None
    # « website » est un champ caché : seul un robot qui remplit tout le renseigne.
    if data.get('website') or data.get('automated'):
        return None
    if not hmac.compare_digest(signature.encode(), _sign(f'{salt}{target}').encode()) or visitor != _visitor(ip, user_agent):
        return None
    if not MIN_SECONDS <= age <= CHALLENGE_SECONDS:
        return None
    if hashlib.sha256(f'{salt}{number}'.encode()).hexdigest() != target:
        return None
    # Chaque défi ne sert qu'une fois.
    if not cache.add(f'captcha-used:{salt}', True, CHALLENGE_SECONDS):
        return None
    return signing.dumps(visitor, salt='captcha-pass')


def has_pass(request, ip):
    """Le laissez-passer ne vaut que pour l'adresse et le navigateur qui ont réussi le captcha."""
    token = request.META.get('HTTP_X_CAPTCHA_PASS', '')
    if not token:
        return False
    try:
        visitor = signing.loads(token, salt='captcha-pass', max_age=PASS_SECONDS)
    except signing.BadSignature:
        return False
    return visitor == _visitor(ip, request.META.get('HTTP_USER_AGENT', ''))
