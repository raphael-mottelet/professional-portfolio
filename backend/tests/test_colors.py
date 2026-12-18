"""Couleurs du fond, réglées dans l'administration."""
import pytest

from professional_portfolio_app.models import SiteColors

URL = '/admin/professional_portfolio_app/sitecolors/'
COLORS = {'experience': '', 'formation': '#00D49E', 'projets': '#B8A9C9', 'social': '#F6E58D', 'project_page': '#F3C9A5'}
pytestmark = pytest.mark.django_db


def test_original_colors_are_ready_to_edit(anonymous):
    assert SiteColors.objects.count() == 1
    assert anonymous.get('/get_colors/').json() == COLORS
    SiteColors.objects.all().delete()
    assert anonymous.get('/get_colors/').json() == COLORS


def test_colors_are_changed_in_the_admin(admin, anonymous):
    pk = SiteColors.objects.get().pk
    assert admin.post(f'{URL}{pk}/change/', {**COLORS, 'experience': '#FA0', 'social': '#123456'}).status_code == 302
    result = anonymous.get('/get_colors/').json()
    assert (result['experience'], result['social']) == ('#FFAA00', '#123456')


@pytest.mark.parametrize('color', ['rouge', '#12345', 'url(x)', '#FFFFFF;}'])
def test_bad_color_is_refused(color, admin):
    pk = SiteColors.objects.get().pk
    assert admin.post(f'{URL}{pk}/change/', {**COLORS, 'projets': color}).status_code == 200
    assert SiteColors.load().projets == '#B8A9C9'


def test_only_one_set_of_colors_and_read_only_api(admin, anonymous):
    assert admin.get(URL + 'add/').status_code == 403
    for method in ('post', 'put', 'patch', 'delete'):
        assert getattr(anonymous, method)('/get_colors/', {}, format='json').status_code in (403, 405)
        assert getattr(admin, method)('/get_colors/', {}, format='json').status_code == 405
