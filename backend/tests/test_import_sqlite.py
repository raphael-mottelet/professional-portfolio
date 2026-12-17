"""Copie de l'ancienne base SQLite."""
import sqlite3
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command

from professional_portfolio_app.models import Education, Experience, Presentation, Project, SocialLink

T = 'professional_portfolio_app_'


@pytest.fixture
def old_base(tmp_path, settings):
    for name in ('p.png', 'e.png', 'github.svg'):
        Path(settings.MEDIA_ROOT, name).write_bytes(b'x')
    path = tmp_path / 'ancienne base.sqlite3'
    with sqlite3.connect(path) as base:
        base.executescript(f'''
            CREATE TABLE {T}presentation (id integer, image text, title text, description text, age text, firstname text, job text, name text);
            CREATE TABLE {T}experience (id integer, date date, title text, description text, status text, location text, imageSrc text);
            CREATE TABLE {T}education (id integer, date text, title text, level text, location text, description text, status text, imageSrc text);
            CREATE TABLE {T}project (id integer, name text, techs text, github text, description text, imageSrc text);
            CREATE TABLE {T}sociallink (id integer, name text, link text, iconSrc text);
            INSERT INTO {T}presentation VALUES (3, 'p.png', 'Ancien titre', 'Texte', '27', 'R', 'Dev', 'M');
            INSERT INTO {T}experience VALUES (4, '2024-05-02', 'Web', 'Mission', 'ongoing', 'paris', 'e.png');
            INSERT INTO {T}experience VALUES (5, '2024-05-02', 'Web', 'Mission', 'ongoing', 'paris', 'e.png');
            INSERT INTO {T}education VALUES (1, '2016', 'BTS', 'BAC+2', 'Compiègne', 'SIO', 'terminated', 'perdue.png');
            INSERT INTO {T}project VALUES (13, 'Jeu', 'Python', 'https://github.com/x', 'Petit jeu', '');
            INSERT INTO {T}sociallink VALUES (6, 'Github', 'https://github.com/x', 'github.svg');
        ''')
    base.close()
    return path


def counts():
    return [m.objects.count() for m in (Presentation, Experience, Education, Project, SocialLink)]


def test_copy_once(old_base, anonymous, db):
    call_command('import_sqlite', file=str(old_base))
    assert counts() == [1, 2, 1, 1, 1]
    assert Education.objects.get().imageSrc.name == ''
    assert anonymous.get('/get_experience/experience/list/').json()[0]['date'] == '2024-05-02'
    call_command('import_sqlite', file=str(old_base))
    assert counts() == [1, 2, 1, 1, 1]


def test_existing_content_is_kept(old_base, items):
    before = [list(m.objects.values()) for m in (Presentation, Project)]
    call_command('import_sqlite', file=str(old_base))
    # La formation et le lien social existaient déjà à l'identique : ils ne sont pas copiés.
    assert counts() == [1, 3, 1, 2, 1]
    assert list(Presentation.objects.values()) == before[0]
    assert before[1][0] in list(Project.objects.values())
    call_command('import_sqlite', file=str(old_base), with_presentation=True)
    assert counts() == [2, 3, 1, 2, 1]


def test_missing_file_is_explained(db, tmp_path):
    with pytest.raises(CommandError, match='introuvable'):
        call_command('import_sqlite', file=str(tmp_path / 'rien'))
    assert not (tmp_path / 'rien').exists()
