"""Lancement de manage.py sans Docker : le .env du projet est chargé."""
import os

import pytest

from backend.local_env import load_local_env

KEYS = ['DJANGO_SECRET_KEY', 'DJANGO_DEBUG', 'POSTGRES_HOST', 'POSTGRES_PORT', 'POSTGRES_PASSWORD']


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    monkeypatch.setattr(os, 'environ', {k: v for k, v in os.environ.items() if k not in KEYS})
    path = tmp_path / '.env'
    path.write_bytes(
        b'\xef\xbb\xbf# commentaire\r\nPOSTGRES_HOST=db\r\nPOSTGRES_PORT=5432\r\n\r\n'
        b'POSTGRES_PASSWORD="a=b#c"\r\nDJANGO_SECRET_KEY=cle\r\nDJANGO_DEBUG=False\r\n'
    )
    return path


def test_env_file_is_loaded(env_file):
    load_local_env('migrate', env_file)
    assert [os.environ[k] for k in KEYS] == ['cle', 'False', 'localhost', '5433', 'a=b#c']


def test_runserver_enables_debug(env_file):
    load_local_env('runserver', env_file)
    assert os.environ['DJANGO_DEBUG'] == 'True'


def test_terminal_variables_take_priority(env_file):
    os.environ.update(DJANGO_DEBUG='False', POSTGRES_HOST='ailleurs')
    load_local_env('runserver', env_file)
    assert (os.environ['DJANGO_DEBUG'], os.environ['POSTGRES_HOST']) == ('False', 'ailleurs')


def test_missing_file_changes_nothing(env_file, tmp_path):
    before = dict(os.environ)
    load_local_env('runserver', tmp_path / 'absent')
    assert os.environ == before
