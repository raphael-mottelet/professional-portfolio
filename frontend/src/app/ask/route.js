import { relay } from '../../api/server/django-relay';

// Question à l'agent : le modèle peut mettre jusqu'à 90 secondes.
export const POST = (request) => relay(request, 'agent/ask', { timeout: 140000 });
