import { relay } from '../../../api/server/django-relay';

// Réponse au captcha.
export const POST = (request) => relay(request, 'captcha/verify');
