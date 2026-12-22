import { relay } from '../../../api/server/django-relay';

// Défi du captcha.
export const GET = (request) => relay(request, 'captcha/challenge');
