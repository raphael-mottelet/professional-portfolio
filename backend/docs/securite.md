# Sécurité

## Exposition

| Couche | Protection |
|---|---|
| nginx | Seuls `mottelet.dev` (site) et `admin.mottelet.dev` (VPN uniquement) répondent ; adresse IP directe ou nom inconnu : connexion coupée |
| Docker | Django publié sur `127.0.0.1:8000` seulement ; la base n'a aucun port publié |
| `AdminHostMiddleware` | `/admin` renvoie 404 sur tout autre nom que `ADMIN_HOST`, même si nginx était mal réglé |
| Next.js | Le navigateur ne parle jamais à Django ; seules quelques routes sont relayées |

## Ordre des middlewares

`AdminHostMiddleware` → CORS → sécurité Django, WhiteNoise, sessions, CSRF, authentification →
`DailyPurgeMiddleware` (purge quotidienne des journaux) → `AntiBotMiddleware` → `AxesMiddleware` (toujours dernier).

## Anti-robots (`visitors_app/middleware.py`)

S'applique aux chemins `/get_*`, `/agent/`, `/captcha/`, `/visits/`. Un superutilisateur connecté n'est pas concerné.

| Vérification | Refus |
|---|---|
| Adresse bloquée à la main | `blocked` |
| Navigateur d'un outil automatisé (curl, python, Selenium, robots d'IA…) | `robot`, enregistré comme événement `robot` |
| En-tête `Origin` absent ou hors de `CORS_ORIGINS` (appel direct de l'API) | `robot` |
| Adresse bloquée automatiquement, sans laissez-passer | `captcha` |
| Plus de `CONTENT_REQUESTS_PER_MINUTE` (120) lectures de contenu par minute, sans laissez-passer | `captcha` |

Lien piège : `/trap/`, invisible sur le site et interdit par `robots.txt`. Seul un robot qui suit tout y arrive ;
son adresse est bloquée automatiquement (sauf moteurs de recherche).

## Captcha local (`visitors_app/captcha.py`)

Preuve de travail, sans service extérieur :

1. `GET /captcha/challenge/` : un `salt` signé (aléa, heure, empreinte adresse + navigateur) et le `target`,
   SHA-256 d'un nombre tiré entre 0 et 300 000 ;
2. le navigateur cherche ce nombre (environ une seconde, dans un Web Worker) ;
3. `POST /captcha/verify/` : signature, empreinte, délai entre 1 s et 5 min, nombre exact, défi jamais utilisé,
   champ caché `website` vide ;
4. réponse : un **laissez-passer** signé, valable 2 h, pour cette adresse et ce navigateur seulement
   (en-tête `X-Captcha-Pass`).

Réussir le captcha lève un blocage automatique et remet le compteur de requêtes à zéro.

## Adresse IP du visiteur

`get_client_ip` lit `X-Forwarded-For` en ne faisant confiance qu'aux `TRUSTED_PROXIES` derniers serveurs (nginx,
puis le serveur Next.js qui transmet l'adresse). À 0, l'en-tête est ignoré : un visiteur ne peut pas inventer son
adresse.

## Divers

- `DEBUG` désactivé par défaut ; `DJANGO_HTTPS=True` : cookies sécurisés, HSTS deux ans, redirection HTTPS ;
- CORS : origines listées seulement, sans cookies ;
- API en JSON uniquement (pas d'interface navigable) ;
- fichiers envoyés servis avec une politique de sécurité qui interdit tout script ([API](api.md#medias)) ;
- secrets lus dans l'environnement, jamais dans le code ;
- journaux contenant des adresses IP effacés après `LOG_RETENTION_DAYS` (92 jours).
