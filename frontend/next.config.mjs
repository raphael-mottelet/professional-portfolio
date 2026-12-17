/** @type {import('next').NextConfig} */
const nextConfig = {
  // Sortie autonome pour l'image Docker uniquement (voir Dockerfile).
  output: process.env.NEXT_STANDALONE === 'true' ? 'standalone' : undefined,
  // Le dossier parent contient un autre node_modules : le projet se limite à ce dossier.
  outputFileTracingRoot: import.meta.dirname,
  turbopack: { root: import.meta.dirname },
  headers: async () => [{
    source: '/:path*',
    headers: [
      { key: 'X-Content-Type-Options', value: 'nosniff' },
      // Le site ne peut pas être affiché à l'intérieur d'un autre.
      { key: 'X-Frame-Options', value: 'DENY' },
      { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
    ],
  }],
};

export default nextConfig;
