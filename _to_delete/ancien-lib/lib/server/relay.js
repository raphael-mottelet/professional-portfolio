// Transmet à Django une demande du visiteur. Seules les adresses déclarées dans src/app existent : il n'y a pas de
// passage général vers l'API, et aucune de ces adresses ne renvoie le contenu du site.
import 'server-only';
import { getBackendUrl, getSiteOrigin, getVisitorHeaders } from './backend';

const MAX_BODY = 32 * 1024;

const refuse = (status, code) => Response.json({ detail: 'Accès refusé.', code }, { status });

// Vrai si la demande vient d'une page du site, et non d'un autre site ou d'un outil.
const isFromSite = (headers) => {
  const origin = headers.get('origin');
  if (origin && origin !== getSiteOrigin()) return false;
  const fetchSite = headers.get('sec-fetch-site');
  return fetchSite ? fetchSite === 'same-origin' : Boolean(origin);
};

export const relay = async (request, path, { timeout = 15000 } = {}) => {
  if (!isFromSite(request.headers)) return refuse(403, 'robot');
  const headers = getVisitorHeaders(request.headers);
  let body;
  if (request.method === 'POST') {
    if (Number(request.headers.get('content-length') ?? 0) > MAX_BODY) return refuse(413, 'size');
    body = await request.text();
    if (body.length > MAX_BODY) return refuse(413, 'size');
    headers['Content-Type'] = 'application/json';
  }
  const pass = request.headers.get('x-captcha-pass');
  if (pass) headers['X-Captcha-Pass'] = pass;
  try {
    const response = await fetch(`${getBackendUrl()}/${path}/`, {
      method: request.method,
      headers,
      body,
      cache: 'no-store',
      redirect: 'manual',
      signal: AbortSignal.timeout(timeout),
    });
    const empty = response.status === 204;
    return new Response(empty ? null : await response.text(), {
      status: response.status,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    });
  } catch (error) {
    console.error(`Relais vers ${path} impossible :`, error.message);
    return Response.json({ detail: 'Indisponible.' }, { status: 502 });
  }
};
