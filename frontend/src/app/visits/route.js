import { relay } from '../../api/server/django-relay';

// Pages vues et clics, pour le tableau de bord du trafic.
export const POST = (request) => relay(request, 'visits');
