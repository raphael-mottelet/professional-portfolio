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
- `src/api/site-api.js` : tous les appels du navigateur au serveur du site (agent, captcha, visites).
- `src/api/server/` : seul lien avec Django, côté serveur (`django.js`), et relais des routes publiques (`django-relay.js`).
- `src/site/` : données communes à tout le site : textes et langue (`language.jsx`), couleurs, contenu fourni par le serveur.
- Le reste vit à côté de son composant : `search-index.js` près de la barre de recherche, `use-lateral-panel.js` près du panneau, `captcha-pass.js` près du captcha, etc.
