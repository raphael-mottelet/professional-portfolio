import { read } from '../../../lib/server/backend';

const KEPT = ['content-type', 'content-length', 'last-modified', 'content-security-policy', 'content-disposition', 'x-content-type-options'];

// Images ajoutées dans l'administration, lues dans Django puis renvoyées telles quelles.
export async function GET(request, { params }) {
  const { path } = await params;
  if (path.some(part => part === '..' || part === '.' || /[\\/\0]/.test(part))) return new Response(null, { status: 404 });
  const since = request.headers.get('if-modified-since');
  try {
    const response = await read(`media/${path.map(encodeURIComponent).join('/')}`, {
      headers: since ? { 'If-Modified-Since': since } : {},
      timeout: 30000,
    });
    if (response.status !== 200 && response.status !== 304) return new Response(null, { status: 404 });
    const headers = new Headers({ 'Cache-Control': 'public, max-age=3600' });
    KEPT.forEach(name => {
      if (response.headers.has(name)) headers.set(name, response.headers.get(name));
    });
    return new Response(response.status === 304 ? null : response.body, { status: response.status, headers });
  } catch {
    return new Response(null, { status: 502 });
  }
}
