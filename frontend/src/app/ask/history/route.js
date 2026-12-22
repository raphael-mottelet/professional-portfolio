import { relay } from '../../../api/server/django-relay';

// Échanges déjà eus avec l'agent depuis la même adresse IP.
export const GET = (request) => relay(request, 'agent/history');
