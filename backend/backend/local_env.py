import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent.parent / '.env'


def load_local_env(command='', env_file=ENV_FILE):
    """Charge le .env du projet quand manage.py est lancé sans Docker.

    Dans Docker, ce fichier n'est pas dans l'image : docker-compose.yml fournit déjà les variables.
    Une variable définie dans le terminal garde la priorité sur le fichier.
    """
    if not env_file.is_file():
        return
    values = {}
    for line in env_file.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = (part.strip() for part in line.split('=', 1))
        if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
            value = value[1:-1]
        values[key] = value

    # L'hôte « db » n'existe qu'entre conteneurs : depuis la machine, la base est publiée sur le port 5433.
    if values.get('POSTGRES_HOST', 'db') == 'db':
        values.update(POSTGRES_HOST='localhost', POSTGRES_PORT='5433')
    # runserver est un serveur de développement : sans debug, il ne sert pas les styles de /admin.
    if command == 'runserver':
        values['DJANGO_DEBUG'] = 'True'

    for key, value in values.items():
        os.environ.setdefault(key, value)
