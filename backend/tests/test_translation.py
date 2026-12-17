"""Traduction du contenu, entièrement en local."""
import io
import json
import zipfile
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command

from professional_portfolio_app.management.commands import download_translation_models
from professional_portfolio_app.models import Experience, Presentation, Project, Translation
from professional_portfolio_app.translation import engine, memory
from professional_portfolio_app.translation.glossary import lookup
from professional_portfolio_app.translation.language import detect_language

SENTENCES = ["Un petit projet en Python.", "A small project in Python.", "Bonjour le monde, ceci est un essai."]


@pytest.fixture(autouse=True)
def models_folder(settings, tmp_path):
    settings.TRANSLATION_MODELS_DIR = tmp_path / 'models'
    engine._load.cache_clear()
    yield
    engine._load.cache_clear()


@pytest.fixture
def fake_engine(monkeypatch):
    calls = []

    def translate(text, source, target):
        calls.append(text)
        return f'[{target}] {text}'
    monkeypatch.setattr(engine, 'translate', translate)
    return calls


@pytest.fixture(scope='session')
def package(tmp_path_factory):
    """Paquet au format d'Argos Translate, avec un minuscule modèle non entraîné."""
    import ctranslate2
    import numpy as np
    import sentencepiece
    folder = tmp_path_factory.mktemp('paquet')
    (folder / 'textes').write_text('\n'.join(SENTENCES * 20), encoding='utf-8')
    sentencepiece.SentencePieceTrainer.train(
        input=str(folder / 'textes'), model_prefix=str(folder / 'sentencepiece'), vocab_size=40, hard_vocab_limit=False, minloglevel=2)
    processor = sentencepiece.SentencePieceProcessor(model_file=str(folder / 'sentencepiece.model'))
    vocabulary = [processor.id_to_piece(i) for i in range(processor.get_piece_size())]
    rng, size = np.random.default_rng(0), 16
    spec = ctranslate2.specs.TransformerSpec.from_config(1, 2)

    def dense(layer, rows, columns, bias=True):
        layer.weight = rng.normal(size=(rows, columns)).astype('float32')
        if bias:
            layer.bias = np.zeros(rows, 'float32')

    def norm(layer):
        layer.gamma, layer.beta = np.ones(size, 'float32'), np.zeros(size, 'float32')

    def embeddings():
        return rng.normal(size=(len(vocabulary), size)).astype('float32')
    for side in (spec.encoder, spec.decoder):
        holders = side.embeddings if isinstance(side.embeddings, list) else [side.embeddings]
        for holder in holders:
            holder.weight = embeddings()
        norm(side.layer_norm)
        for layer in side.layer:
            for attention, count in [(layer.self_attention, 3)] + ([(layer.attention, 2)] if hasattr(layer, 'attention') else []):
                widths = {3: [size * 3, size], 2: [size, size * 2, size]}[count]
                for linear, rows in zip(attention.linear, widths):
                    dense(linear, rows, size)
                norm(attention.layer_norm)
            dense(layer.ffn.linear_0, size * 2, size)
            dense(layer.ffn.linear_1, size, size * 2)
            norm(layer.ffn.layer_norm)
    dense(spec.decoder.projection, len(vocabulary), size)
    spec.register_source_vocabulary(vocabulary)
    spec.register_target_vocabulary(vocabulary)
    spec.validate()
    spec.optimize()
    (folder / 'model').mkdir()
    spec.save(str(folder / 'model'))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for path in [*(folder / 'model').iterdir(), folder / 'sentencepiece.model']:
            archive.write(path, f'translate-xx/{path.relative_to(folder).as_posix()}')
        archive.writestr('translate-xx/metadata.json', json.dumps({'package_version': '1.9'}))
        archive.writestr('translate-xx/stanza/inutile.bin', b'x')
        archive.writestr('translate-xx/model/../../../evasion.txt', b'x')
    return buffer.getvalue()


def test_download_then_translate_offline(package, monkeypatch, settings):
    urls = []
    monkeypatch.setattr(download_translation_models.urllib.request, 'urlopen', lambda request, timeout: urls.append(request.full_url) or io.BytesIO(package))
    call_command('download_translation_models')
    assert urls == [download_translation_models.URL.format('fr', 'en'), download_translation_models.URL.format('en', 'fr')]
    files = {p.relative_to(settings.TRANSLATION_MODELS_DIR).as_posix() for p in Path(settings.TRANSLATION_MODELS_DIR).rglob('*') if p.is_file()}
    assert {'fr_en/model/model.bin', 'en_fr/sentencepiece.model'} <= files
    assert not any('inutile' in f or 'evasion' in f for f in files)

    result = engine.translate('Un petit projet.\n\nBonjour le monde. Ceci est un essai.', 'fr', 'en')
    assert isinstance(result, str) and result.count('\n') == 2

    call_command('download_translation_models')
    assert len(urls) == 2  # déjà présents : rien n'est retéléchargé


def test_failed_download_is_explained(monkeypatch):
    def fail(request, timeout):
        raise OSError('hors ligne')
    monkeypatch.setattr(download_translation_models.urllib.request, 'urlopen', fail)
    with pytest.raises(CommandError, match='Impossible de récupérer'):
        call_command('download_translation_models')


@pytest.mark.parametrize('text,language', [
    ('As a seasoned developer with a passion for building robust web applications', 'en'),
    ('small todo list using reactjs with a small django api', 'en'),
    ('mission de developpement web', 'fr'),
    ('bts sio slam à compiegne', 'fr'),
    ('1st year of health studies', 'en'),
    ('septembre 2024 - juin 2026', 'fr'),
    ('BTS SIO SLAM', None), ('PACES UPJV', None), ('2016', None), ('2024-05-11', None), ('Bachelor DEVOPS', None),
])
def test_detect_language(text, language):
    assert detect_language(text) == language


@pytest.mark.parametrize('text,expected', [
    ('Prénom: Raphaël', ('Prénom : Raphaël', 'First name: Raphaël')),
    ('Nom: Mottelet', ('Nom : Mottelet', 'Last name: Mottelet')),
    ('Age: 27', ('Âge : 27', 'Age: 27')),
    ('Developpement web', ('Développement web', 'Web development')),
    ('Welcome on my portfolio', ('Bienvenue sur mon portfolio', 'Welcome to my portfolio')),
    ('Projet: inconnu', None), ('Nom', ('Nom', 'Last name')),
])
def test_glossary(text, expected):
    assert lookup(text) == expected


def test_split_sentences():
    assert engine.split_sentences('Version 2.5 prête. Elle marche ! 3 tests.') == ['Version 2.5 prête.', 'Elle marche !', '3 tests.']


def test_content_is_translated_both_ways(fake_engine, anonymous, db):
    Project.objects.create(name='Jeu', techs='Python', description='Un petit jeu en Python')
    Project.objects.create(name='Game', techs='Python', description='A small game made with Python')
    french, english = [p['translations'] for p in anonymous.get('/get_projects/projects/list/').json()]
    assert french == {'fr': {'description': 'Un petit jeu en Python', 'details': ''}, 'en': {'description': '[en] Un petit jeu en Python', 'details': ''}}
    assert english == {'fr': {'description': '[fr] A small game made with Python', 'details': ''}, 'en': {'description': 'A small game made with Python', 'details': ''}}


def test_proper_names_are_never_translated(fake_engine, anonymous, db):
    item = Presentation.objects.create(title='BTS SIO', description='x', firstname='Raphaël', name='Nom: Dévelop Le Petit', age='27', job='')
    result = anonymous.get(f'/get_presentation/presentation/{item.pk}/details/').json()['translations']
    assert (result['en']['firstname'], result['en']['name'], result['en']['title']) == ('Raphaël', 'Last name: Dévelop Le Petit', 'BTS SIO')
    assert fake_engine == []


def test_changed_text_is_translated_again_and_manual_fix_is_kept(fake_engine, admin, items, db):
    item = items['experience']
    Experience.objects.filter(pk=item.pk).update(description='Une mission dans une école')
    item.refresh_from_db()
    item.save()
    translation = Translation.objects.get(source='Une mission dans une école')
    url = f'/admin/professional_portfolio_app/translation/{translation.pk}/change/'
    assert admin.post(url, {'french': translation.french, 'english': 'An assignment at a school'}).status_code == 302
    item.save()
    call_command('translate_content')
    translation.refresh_from_db()
    assert (translation.english, translation.status) == ('An assignment at a school', Translation.MANUAL)
    assert admin.get('/admin/professional_portfolio_app/translation/').status_code == 200


def test_without_model_content_is_saved_then_translated_later(anonymous, db, monkeypatch):
    Project.objects.create(name='Jeu', techs='x', description='Un petit jeu')
    assert Translation.objects.get().status == Translation.PENDING
    assert anonymous.get('/get_projects/projects/list/').json()[0]['translations']['en'] == {'description': 'Un petit jeu', 'details': ''}
    monkeypatch.setattr(engine, 'translate', lambda *args: 'A small game')
    call_command('translate_content')
    assert anonymous.get('/get_projects/projects/list/').json()[0]['translations']['en'] == {'description': 'A small game', 'details': ''}
    Project.objects.all().delete()
    call_command('translate_content')
    assert not Translation.objects.exists()


def test_engine_error_never_blocks_saving(monkeypatch, db):
    def crash(*args):
        raise RuntimeError('modèle abîmé')
    monkeypatch.setattr(engine, 'translate', crash)
    Project.objects.create(name='Jeu', techs='x', description='Un petit jeu')
    assert Translation.objects.get().status == Translation.PENDING


def test_list_reads_translations_once(anonymous, db, django_assert_num_queries):
    for i in range(5):
        Project.objects.create(name='x', techs='x', description=f'Un petit jeu {i}')
    # Adresse bloquée ou non, projets, technologies, galeries, traductions.
    with django_assert_num_queries(5):
        anonymous.get('/get_projects/projects/list/')


def test_every_field_exists():
    for name, fields in memory.FIELDS.items():
        model = {'Presentation': Presentation, 'Experience': Experience, 'Project': Project}.get(name)
        if model:
            assert set(fields) <= {f.name for f in model._meta.fields}
