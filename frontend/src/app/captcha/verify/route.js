import { relay } from '../../../lib/server/relay';

// Réponse au captcha.
export const POST = (request) => relay(request, 'captcha/verify');
