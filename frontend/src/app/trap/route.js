import { getBackendUrl, getVisitorHeaders } from '../../lib/server/backend';

// Lien piège : seul un robot qui suit tout arrive ici. Django retient son adresse.
export async function GET(request) {
  await fetch(`${getBackendUrl()}/trap/`, { headers: getVisitorHeaders(request.headers), signal: AbortSignal.timeout(5000) }).catch(() => {});
  return new Response(null, { status: 204 });
}
