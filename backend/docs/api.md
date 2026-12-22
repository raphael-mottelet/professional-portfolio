# API

Lecture publique, écriture réservée à un superutilisateur connecté à `/admin` (`IsAdminOrReadOnly`). Le contenu se
modifie dans l'administration ; les routes d'écriture existent pour garder le contrat de l'ancien backend.

En production, **aucune de ces routes n'est joignable depuis Internet** : nginx ne transmet à Django que
`admin.mottelet.dev`. Le serveur Next.js lit le contenu par le réseau interne de Docker et relaie `/ask`,
`/captcha/*`, `/visits`, `/trap` et `/media/*`.

## Contenu

Préfixes (tous servent les mêmes routes, `professional_portfolio_app/app_urls.py`) : `get_presentation/`,
`get_experience/`, `get_education/`, `get_projects/`, `get_social-links/`. Le front utilise le préfixe de la rubrique.

| Méthode | Route | Rôle |
|---|---|---|
| GET | `…/<rubrique>/list/` | Liste |
| GET | `…/<rubrique>/<pk>/details/` | Un élément |
| POST | `…/<rubrique>/create/` | Création (admin) |
| PUT, PATCH | `…/<rubrique>/<pk>/update/` | Modification (admin) |
| DELETE | `…/<rubrique>/<pk>/destroy/` | Suppression (admin) |

`<rubrique>` : `presentation`, `experience`, `education`, `projects`, `social-links`. Sans barre finale, `/list`
redirige (301) vers `/list/`.

Champs renvoyés (figés par `tests/test_contract.py`) :

| Rubrique | Champs |
|---|---|
| presentation | `id, image, title, description, firstname, name, age, job, cv, cv_en, photos, translations` |
| experience | `id, date, imageSrc, title, location, description, status, translations` |
| education | `id, date, imageSrc, title, level, location, status, description, translations` |
| projects | `id, name, imageSrc, techs, github, description, details, technologies, gallery, deployed, git_repo, personal, company, translations` |
| social-links | `id, iconSrc, name, link` |

`translations` : versions française et anglaise des champs traduisibles ([Traduction](ia/traduction.md)).
Les expériences sont triées de la plus récente à la plus ancienne (`Meta.ordering = ['-date', '-id']`).

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/get_colors/` | Couleurs de fond choisies dans l'administration |
| GET | `/media/<chemin>` | Fichiers envoyés (images, CV) |
| GET | `/health/` | Santé pour Docker : l'application répond et la base est joignable |
| GET | `/robots.txt` | Interdit `/trap/`, `/admin/`, `/agent/` |
| GET | `/` | Redirige vers `FRONTEND_URL` |

## Routes publiques des visiteurs

Sans compte ni cookie (`PublicView`).

| Méthode | Route | Corps | Réponse | Limite |
|---|---|---|---|---|
| GET | `/captcha/challenge/` | — | `{salt, target, max, signature}` | 20/min |
| POST | `/captcha/verify/` | `{salt, target, signature, number}` | `{pass}` ou 400 | 20/min |
| POST | `/agent/ask/` | `{question, language}` + en-tête `X-Captcha-Pass` | `{answer, translations}` | 8/min, 80/jour |
| GET | `/agent/history/` | — | `{history: [{question, answer, language, translations}]}` : 20 derniers échanges de la même adresse IP | 30/min |
| POST | `/visits/` | `{events: [{kind, path, category, element, referrer}]}` (20 au plus) | 204 | 60/min |
| GET | `/trap/` | — | Bloque l'adresse (sauf moteurs de recherche) | — |

Erreurs de `/agent/ask/` :

| Code | `code` | Cas |
|---|---|---|
| 400 | — | Question absente, vide ou de plus de 300 caractères |
| 403 | `captcha` | Laissez-passer absent, expiré, ou d'un autre navigateur |
| 403 | `robot` / `blocked` | Refus de l'anti-robots ([Sécurité](securite.md)) |
| 429 | — | Limite atteinte |

## Médias

`serve_media` (`backend/views.py`) ajoute à chaque fichier :

- `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; sandbox` : un fichier envoyé ne peut
  exécuter aucun code dans le navigateur ;
- `X-Content-Type-Options: nosniff` ;
- `Content-Disposition: attachment` pour tout ce qui n'est pas une image (les CV sont téléchargés, pas ouverts).

Le relais Next.js (`/media/[...path]`) garde ces en-têtes et ajoute un cache d'une heure.
