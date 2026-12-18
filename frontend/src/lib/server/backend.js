// Seul lien avec Django, côté serveur uniquement : le navigateur n'a jamais son adresse et ne peut pas l'appeler.
import 'server-only';

// Lues au démarrage du serveur, pas à la construction : la même image sert sur le PC et en ligne.
export const getBackendUrl = () => process.env.BACKEND_URL || 'http://127.0.0.1:8000';
export const getSiteOrigin = () => process.env.SITE_ORIGIN || 'http://localhost:3000';

// Lecture seule : une connexion coupée au mauvais moment est retentée une fois.
export const read = async (path, { timeout = 10000, ...options } = {}) => {
  const send = () => fetch(`${getBackendUrl()}/${path}`, { cache: 'no-store', redirect: 'manual', ...options, signal: AbortSignal.timeout(timeout) });
  try {
    return await send();
  } catch (error) {
    if (error.name === 'TimeoutError') throw error;
    return send();
  }
};

// Django applique ses limites par visiteur : il doit savoir de qui vient la demande.
export const getVisitorHeaders = (headers) => ({
  'User-Agent': headers.get('user-agent') ?? '',
  'X-Forwarded-For': headers.get('x-forwarded-for')?.split(',').pop().trim() ?? '',
  Origin: getSiteOrigin(),
});

const LISTS = {
  presentation: 'get_presentation/presentation',
  experience: 'get_experience/experience',
  education: 'get_education/education',
  projects: 'get_projects/projects',
  social: 'get_social-links/social-links',
};

// Les images passent aussi par le site : http://backend:8000/media/x devient /media/x.
const hideBackend = (json) => json.replace(/"https?:\/\/[^"/]+\/media\//g, '"/media/');

// Tout le contenu du site, ou la raison pour laquelle Django ne l'a pas donné (« captcha », « blocked »...).
export const loadContent = async (headers) => {
  try {
    const lists = await Promise.all(Object.entries(LISTS).map(async ([name, path]) => {
      const response = await read(`${path}/list/`, { headers: getVisitorHeaders(headers) });
      const text = await response.text();
      if (!response.ok) {
        let code = 'failed';
        try {
          code = JSON.parse(text).code ?? code;
        } catch {
          // Réponse d'erreur sans détail.
        }
        throw Object.assign(new Error(`${path} : ${response.status}`), { code });
      }
      return [name, JSON.parse(hideBackend(text))];
    }));
    return { lists: Object.fromEntries(lists) };
  } catch (error) {
    if (!error.code || error.code === 'failed') console.error('Contenu indisponible :', error.message);
    return { refusal: typeof error.code === 'string' && /^[a-z]+$/.test(error.code) ? error.code : 'failed' };
  }
};

// Couleurs choisies dans l'administration. Facultatives : sans réponse, le site garde celles d'origine.
export const loadColors = async (headers) => {
  try {
    const response = await read('get_colors/', { headers: getVisitorHeaders(headers) });
    if (!response.ok) return {};
    return Object.fromEntries(Object.entries(await response.json()).filter(([, color]) => /^#[0-9a-f]{6}$/i.test(color)));
  } catch {
    return {};
  }
};
