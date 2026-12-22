"""CV de la présentation, en français et en anglais : un PDF chacun, remplacé à chaque envoi, proposé au téléchargement."""
import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from professional_portfolio_app.models import Presentation
from professional_portfolio_app.validators import validate_cv

PDF = b'%PDF-1.7\n%test\n'
URL = '/admin/professional_portfolio_app/presentation/{}/change/'


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    return tmp_path


def pdf(name='cv.pdf', content=PDF):
    return SimpleUploadedFile(name, content, content_type='application/pdf')


@pytest.mark.django_db
def test_a_new_cv_replaces_the_previous_one(media):
    item = Presentation.objects.create(title='T', description='D', image='p.png', cv=pdf('ancien.pdf'))
    old = media / item.cv.name
    assert old.exists()
    item.cv = pdf('nouveau.pdf')
    item.save()
    assert not old.exists() and (media / item.cv.name).exists()
    assert [p.name for p in (media / 'cv').iterdir()] == [item.cv.name.split('/')[-1]]
    # « Effacer » dans l'administration : plus de fichier, plus de bouton.
    item.cv = ''
    item.save()
    assert not list((media / 'cv').iterdir())


@pytest.mark.django_db
def test_the_file_goes_with_the_presentation(media):
    item = Presentation.objects.create(title='T', description='D', image='p.png', cv=pdf())
    path = media / item.cv.name
    item.delete()
    assert not path.exists()


@pytest.mark.parametrize('file, message', [
    (pdf('cv.docx'), 'PDF'),
    (pdf('cv.pdf', b'<html>pas un pdf</html>'), 'pas un PDF valide'),
    (pdf('cv.pdf', b'%PDF-' + b'0' * (10 * 1024 * 1024)), '10 Mo'),
])
def test_only_real_pdfs(file, message):
    with pytest.raises(ValidationError, match=message):
        validate_cv(file)
    validate_cv(pdf())


@pytest.mark.django_db
def test_cv_in_the_api_and_the_admin(anonymous, admin):
    item = Presentation.objects.create(title='T', description='D', image='p.png')
    assert anonymous.get('/get_projects/presentation/list/').json()[0]['cv'] is None
    response = admin.post(URL.format(item.pk), {
        'title': 'T', 'description': 'D', 'firstname': 'R', 'name': 'M', 'age': '27', 'job': 'Dev', 'cv': pdf(), 'new_watermark': 'on',
        'photos-TOTAL_FORMS': 0, 'photos-INITIAL_FORMS': 0})
    assert response.status_code == 302, response.context['adminform'].form.errors
    item.refresh_from_db()
    assert item.cv.name.startswith('cv/') and anonymous.get('/get_projects/presentation/list/').json()[0]['cv'].endswith('.pdf')
    # Un faux PDF est refusé par le formulaire.
    response = admin.post(URL.format(item.pk), {
        'title': 'T', 'description': 'D', 'firstname': 'R', 'name': 'M', 'age': '27', 'job': 'Dev', 'cv': pdf(content=b'MZ'),
        'photos-TOTAL_FORMS': 0, 'photos-INITIAL_FORMS': 0})
    assert response.status_code == 200 and 'pas un PDF valide' in response.content.decode()


@pytest.mark.django_db
def test_english_cv_is_independent(media, anonymous):
    item = Presentation.objects.create(title='T', description='D', image='p.png', cv=pdf('fr.pdf'), cv_en=pdf('en.pdf'))
    french, english = media / item.cv.name, media / item.cv_en.name
    assert anonymous.get('/get_projects/presentation/list/').json()[0]['cv_en'].endswith('.pdf')
    # Remplacer l'anglais ne touche pas au français.
    item.cv_en = pdf('en2.pdf')
    item.save()
    assert french.exists() and not english.exists() and (media / item.cv_en.name).exists()
    # « Effacer » l'anglais : son bouton disparaît, le français reste.
    item.cv_en = ''
    item.save()
    assert french.exists() and anonymous.get('/get_projects/presentation/list/').json()[0]['cv_en'] is None
    item.cv_en = pdf('en3.pdf')
    item.save()
    english = media / item.cv_en.name
    item.delete()
    assert not french.exists() and not english.exists()


@pytest.mark.django_db
def test_english_cv_in_the_admin(admin):
    item = Presentation.objects.create(title='T', description='D', image='p.png')
    data = {'title': 'T', 'description': 'D', 'firstname': 'R', 'name': 'M', 'age': '27', 'job': 'Dev',
            'photos-TOTAL_FORMS': 0, 'photos-INITIAL_FORMS': 0}
    response = admin.post(URL.format(item.pk), {**data, 'cv_en': pdf('resume.pdf')})
    assert response.status_code == 302, response.context['adminform'].form.errors
    item.refresh_from_db()
    assert item.cv_en.name.startswith('cv/') and not item.cv
    response = admin.post(URL.format(item.pk), {**data, 'cv_en': pdf('resume.pdf', b'MZ')})
    assert response.status_code == 200 and 'pas un PDF valide' in response.content.decode()
