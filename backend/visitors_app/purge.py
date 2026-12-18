"""Effacement complet d'un journal depuis l'administration, après confirmation."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse


def purge_view(model_admin, request, queryset, permission, what, back):
    """GET : page de confirmation. POST : tout est effacé, puis retour à la page d'origine."""
    if not request.user.has_perm(permission):
        raise PermissionDenied
    if request.method == 'POST':
        count = queryset.delete()[0]
        messages.success(request, f'{what.capitalize()} : {count} ligne{"s" if count > 1 else ""} effacée{"s" if count > 1 else ""}.')
        return HttpResponseRedirect(back)
    return TemplateResponse(request, 'admin/visitors_app/purge_confirm.html', {
        **model_admin.admin_site.each_context(request),
        'title': f'Effacer {what}',
        'opts': model_admin.model._meta,
        'what': what,
        'count': queryset.count(),
        'back': back,
    })
