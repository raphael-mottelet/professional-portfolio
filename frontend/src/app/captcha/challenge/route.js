import { relay } from '../../../lib/server/relay';

// Défi du captcha.
export const GET = (request) => relay(request, 'captcha/challenge');
