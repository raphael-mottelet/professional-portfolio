# Front du portfolio

Next.js (App Router), React et CSS natif, en JavaScript.

## Lancement local

```bash
npm install
npm run dev
```

Le site est sur http://localhost:3000. Le backend doit tourner sur l'adresse indiquée
par `BACKEND_URL` dans `.env` (http://127.0.0.1:8000 par défaut), lue par le serveur uniquement.

## Autres commandes

- `npm run build` puis `npm start` : version de production. Relancer le build après un changement de `.env`.
- `npm run lint` : vérification du code.

## Organisation

- `src/app/` : une page par URL, et `layout.js` qui charge les styles.
- `src/components/` : les composants et leurs fichiers CSS, comme dans l'ancien front.
- `src/lib/api.js` : tous les appels au backend.
