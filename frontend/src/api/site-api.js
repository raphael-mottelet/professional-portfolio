// Tous les échanges avec le serveur du site. Django n'est pas joignable d'ici : voir api/server.
import { getPass, requestCaptcha } from '../components/popup/captcha-pass';
import { getSiteContent } from '../site/content';

const post = (path, data, options) => fetch(path, {
  ...options,
  method: 'POST',
  headers: { 'Content-Type': 'application/json', ...options?.headers },
  body: JSON.stringify(data),
});

// Le contenu est déjà dans la page. S'il a été refusé (trop de requêtes, piège à robots), le captcha débloque l'accès.
export const fetchList = async (name) => {
  const { lists, refusal } = getSiteContent();
  if (lists) return { ok: true, json: async () => lists[name] };
  if (refusal === 'captcha' && await requestCaptcha()) window.location.reload();
  return { ok: false };
};

// Si le captcha est demandé, la fenêtre s'ouvre, puis l'appel est refait une fois.
export const askAgent = async (data) => {
  const send = () => post('/ask', data, { headers: getPass() ? { 'X-Captcha-Pass': getPass() } : {} });
  const response = await send();
  if (response.status !== 403) return response;
  const { code } = await response.clone().json().catch(() => ({}));
  return code === 'captcha' && await requestCaptcha() ? send() : response;
};

// Échanges déjà eus depuis la même adresse IP, réaffichés à l'ouverture de l'agent.
export const fetchAgentHistory = () => fetch('/ask/history', { cache: 'no-store' });

export const fetchChallenge = () => fetch('/captcha/challenge', { cache: 'no-store' });

export const verifyCaptcha = (data) => post('/captcha/verify', data);

// keepalive : l'envoi aboutit même si le visiteur quitte la page.
export const sendVisits = (data) => post('/visits', data, { keepalive: true });
