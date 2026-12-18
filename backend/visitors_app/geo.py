"""Position approximative d'une adresse IP, lue dans une base locale : aucune adresse n'est envoyée à un service extérieur.

Base « IP to City Lite » de DB-IP (https://db-ip.com), licence CC BY 4.0 : la mention « IP Geolocation by DB-IP » est
affichée sous la carte. Elle est téléchargée et mise à jour par la commande download_geoip.
"""
import ipaddress
import os
from functools import lru_cache

from django.conf import settings

try:
    import maxminddb
except ImportError:  # pragma: no cover - dépendance de requirements.txt
    maxminddb = None

FILENAME = 'dbip-city-lite.mmdb'


def database_path():
    return os.path.join(settings.GEOIP_DIR, FILENAME)


@lru_cache(maxsize=1)
def _open(path, modified):
    # « modified » : une base remplacée par la mise à jour est rouverte.
    return maxminddb.open_database(path)


def get_reader():
    path = database_path()
    if maxminddb is None or not os.path.isfile(path):
        return None
    try:
        return _open(path, os.path.getmtime(path))
    except (OSError, ValueError, RuntimeError):
        return None


def is_available():
    return get_reader() is not None


def _name(record, key):
    names = (record.get(key) or {}).get('names') or {}
    return names.get('fr') or names.get('en') or ''


def locate(ip):
    """{'city', 'country', 'lat', 'lon'}, ou None : adresse privée (VPN, réseau local), inconnue, ou base absente."""
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return None
    if not address.is_global:
        return None
    reader = get_reader()
    if reader is None:
        return None
    try:
        record = reader.get(str(address)) or {}
    except (ValueError, TypeError):
        return None
    location = record.get('location') or {}
    if location.get('latitude') is None or location.get('longitude') is None:
        return None
    return {
        'city': _name(record, 'city'),
        'country': _name(record, 'country'),
        'lat': float(location['latitude']),
        'lon': float(location['longitude']),
    }


def describe(place):
    """« Paris, France », ou chaîne vide."""
    if not place:
        return ''
    return ', '.join(part for part in (place['city'], place['country']) if part)
