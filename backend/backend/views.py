import mimetypes

from django.conf import settings
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.static import serve


# Python 3.12 ne connaît pas ce format, et l'image Docker n'a pas de liste système pour le compléter.
mimetypes.add_type('image/webp', '.webp')


def serve_media(request, path):
    """Sert les médias sans jamais laisser un fichier exécuter du code dans le navigateur."""
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    response['Content-Security-Policy'] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    response['X-Content-Type-Options'] = 'nosniff'
    if not response.get('Content-Type', 'image/').startswith('image/'):
        response['Content-Disposition'] = 'attachment'
    return response


def health(request):
    """Vérification de santé pour Docker : l'application répond et la base est joignable."""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except DatabaseError:
        return JsonResponse({'status': 'error'}, status=503)
    return JsonResponse({'status': 'ok'})
