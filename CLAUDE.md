# Refonte du projet : front Next.js, backend, Docker

## Objectif

1. **Front** : migrer le front actuel vers Next.js / React, à l'identique autant que possible.
2. **Backend** : corriger ce qui est vulnérable ou mal organisé, ajouter des tests unitaires.
3. **Docker** : faire tourner front, backend et PostgreSQL en local avec `docker compose`.

Les phases se font **dans cet ordre**. Ne commence pas une phase avant que la précédente soit terminée et validée par l'utilisateur.

## Règles impératives

- **Pendant la phase front, ne touche ni au backend ni aux autres éléments du projet.**
- **Les routes et les appels API présents dans le front actuel ne changent pas**, ni pendant la phase front, ni pendant la phase backend : mêmes URL, méthodes, paramètres, corps, réponses et codes d'erreur.
- **Garde le plus de fonctionnalités possible.** Ne supprime pas l'organisation des boutons ni les animations, notamment celle du panneau latéral.
- Si une fonctionnalité est trop dépréciée, recrée-la avec une solution actuelle, pour un résultat le plus similaire possible. Note-la dans le tableau « Fonctionnalités remplacées ».
- **Teste et visualise les résultats** dans un navigateur. Un build qui passe ne suffit pas.
- N'ajoute ni fonctionnalité ni changement de design non demandé.
- N'écris jamais de secret dans le code, les Dockerfiles ou Git.
- Ne supprime ni l'ancien front, ni un volume ou des données PostgreSQL sans accord explicite.

## Structure cible

```text
/
├── CLAUDE.md
├── docker-compose.yml
├── Dockerfile              # base de données PostgreSQL
├── .dockerignore
├── .env.example            # versionné, sans vraie valeur
├── .env                    # local, ignoré par Git
├── db/init/                # scripts SQL d'initialisation
├── frontend/
│   ├── Dockerfile
│   └── .dockerignore
├── frontend-legacy/        # ancien front, référence temporaire
└── backend/
    ├── Dockerfile
    ├── .dockerignore
    ├── requirements.txt    # existe déjà
    ├── requirements-dev.txt
    └── tests/
```

## Phase 0 : état des lieux

Lecture seule. Remplis les sections « Projet actuel », « Contrat d'API » et « Inventaire du front » en bas de ce fichier.

- [x] Identifier les technologies, versions et commandes de lancement du front et du backend.
- [x] Lister les pages, composants, boutons, animations, formulaires et raccourcis.
- [x] Relever **tous** les appels réseau du front (`fetch`, `axios`, XHR, WebSocket, SSE, formulaires, uploads).
- [x] Relever l'authentification (cookie, token, stockage) et les clés `localStorage` / `sessionStorage`.
- [x] Relever la version de PostgreSQL, le schéma, les migrations et les données à conserver.
- [x] Lancer l'ancien front et faire des captures de chaque écran, panneau latéral ouvert et fermé, en desktop et mobile.
- [x] Vérifier que le projet est sous Git, puis travailler sur une branche dédiée.

## Phase 1 : front Next.js

### Mise en place

- [ ] Conserver l'ancien front dans `frontend-legacy/`, puis créer le nouveau dans `frontend/`.
- [ ] Utiliser la dernière version stable de Next.js, avec App Router et TypeScript.
- [ ] Reprendre les styles existants (couleurs, polices, espacements, breakpoints) avant toute réécriture.

### Migration

- [ ] Reproduire les URL des pages existantes.
- [ ] Centraliser les appels API dans un seul module, sans modifier leur contrat.
- [ ] Lire l'URL du backend dans une variable d'environnement, jamais en dur.
- [ ] Migrer d'abord la mise en page et le panneau latéral, puis les écrans un par un.
- [ ] Reproduire les animations : durée, courbe, sens, état initial et final.
- [ ] Conserver les états de chargement, d'erreur et de liste vide.

### Points d'attention

- Réserve `"use client"` aux composants qui utilisent état, événements ou API du navigateur.
- `window`, `document` et `localStorage` n'existent pas côté serveur : accède-y dans un effet ou un gestionnaire d'événement.
- Remplace les manipulations directes du DOM (jQuery, `innerHTML`) par de l'état React.
- Pour une animation de fermeture, garde l'élément monté jusqu'à la fin de la transition.

### Terminé quand

- [ ] Lint, vérification TypeScript et build de production passent sans erreur.
- [ ] Chaque ligne de l'inventaire est testée dans le navigateur.
- [ ] Chaque écran est comparé aux captures de l'ancien front, en desktop et mobile.
- [ ] L'ouverture et la fermeture du panneau latéral sont vérifiées en mouvement, pas seulement sur capture.
- [ ] Les requêtes émises correspondent au contrat d'API (onglet réseau).
- [ ] La console ne contient ni erreur ni avertissement d'hydratation.
- [ ] Aucun fichier du backend n'a été modifié.
- [ ] L'utilisateur a validé le résultat.

Si le backend ne peut pas être lancé, teste avec des réponses simulées et signale clairement ce qui n'a pas été vérifié en conditions réelles.

## Phase 2 : backend

### Audit avant modification

Présente à l'utilisateur la liste des problèmes trouvés, classés par gravité, **avant** de modifier le code. À vérifier :

- [ ] Injections SQL : requêtes construites par concaténation.
- [ ] Secrets en dur, y compris dans l'historique Git (les signaler pour rotation).
- [ ] Authentification, autorisation et hachage des mots de passe.
- [ ] Validation des entrées et des fichiers envoyés.
- [ ] CORS trop permissif, mode debug actif, erreurs internes exposées au client.
- [ ] Dépendances vulnérables : `uvx pip-audit -r requirements.txt`.
- [ ] Connexions à la base non fermées, code dupliqué, fichiers trop volumineux.

### Refonte

- [ ] Écrire d'abord des tests qui figent le comportement actuel des routes.
- [ ] Corriger les vulnérabilités, par gravité décroissante.
- [ ] Séparer routes, logique métier, accès aux données et configuration.
- [ ] Garder le framework actuel, sauf accord de l'utilisateur.
- [ ] Lire toute la configuration dans les variables d'environnement.
- [ ] Mettre à jour `requirements.txt` avec des versions figées.
- [ ] Ajouter une vérification de santé pour Docker, sans modifier les routes existantes.

Si corriger une faille impose de changer le contrat d'API, arrête-toi et demande.

### Tests unitaires : pytest et uv

- Les tests vont dans `backend/tests/`.
- Les tests unitaires ne dépendent ni du réseau ni de la vraie base.
- Couvre pour chaque route : cas nominal, entrée invalide, accès refusé, ressource absente.
- Ajoute un test de non-régression par vulnérabilité corrigée.

```bash
cd backend
uv venv
uv pip install -r requirements.txt -r requirements-dev.txt
uv run --no-project pytest
```

### Terminé quand

- [ ] Tous les tests passent.
- [ ] Les vulnérabilités sont corrigées, ou listées avec la raison de leur report.
- [ ] Le nouveau front fonctionne avec le backend sans modification de ses appels.

## Phase 3 : Docker et exécution locale

### Services

| Service | Dockerfile | Port local par défaut | Rôle |
|---|---|---|---|
| `db` | `/Dockerfile` | 5432 | Lancement et configuration de PostgreSQL |
| `backend` | `/backend/Dockerfile` | 8000 | API |
| `frontend` | `/frontend/Dockerfile` | 3000 | Next.js |

Reprends les ports actuels du projet s'ils sont différents.

### À faire

- [ ] `db` : image PostgreSQL de la **même version majeure** que l'actuelle, volume nommé, healthcheck `pg_isready`.
- [ ] `backend` : dépendances installées avec uv, utilisateur non root, démarrage quand `db` est `healthy`.
- [ ] `frontend` : build multi-étapes, sortie `standalone`, utilisateur non root.
- [ ] Publier les ports sur `127.0.0.1` uniquement.
- [ ] Remplacer les URL et hôtes de production par des variables adaptées au local.
- [ ] Créer `.env.example` et ajouter `.env` au `.gitignore`.

### Variables d'environnement

Garde les noms déjà utilisés par le projet. À défaut :

| Variable | Exemple local | Utilisée par |
|---|---|---|
| `POSTGRES_USER` | `app` | db |
| `POSTGRES_PASSWORD` | à définir | db |
| `POSTGRES_DB` | `app` | db |
| `DATABASE_URL` | `postgresql://app:<mot_de_passe>@db:5432/app` | backend |
| `CORS_ORIGINS` | `http://localhost:3000` | backend |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | frontend |

### Pièges connus

- Entre conteneurs, l'hôte est le nom du service (`db`, `backend`), pas `localhost`.
- Le navigateur, lui, ne connaît pas `backend` : `NEXT_PUBLIC_API_URL` doit pointer vers `localhost`.
- Les variables `NEXT_PUBLIC_*` sont figées au build : passe-les en `build.args` et reconstruis l'image après un changement.
- Les scripts de `/docker-entrypoint-initdb.d` ne s'exécutent que si le volume est vide.
- `docker compose down -v` **supprime les données**. Ne l'utilise pas sans accord.
- Fais un `pg_dump` avant de brancher une base existante sur la nouvelle configuration.

### Terminé quand

- [ ] Après `cp .env.example .env` et saisie des valeurs, `docker compose up --build` démarre tout.
- [ ] Les trois services fonctionnent et un parcours complet marche dans le navigateur.
- [ ] Les données sont conservées après `docker compose down` puis `up`.
- [ ] Le README explique le lancement local.

## Méthode de travail

- Fais des commits petits et thématiques.
- Coche les cases au fur et à mesure et tiens ce fichier à jour.
- En fin de phase, résume ce qui a changé, ce qui a été testé et ce qui ne l'a pas été.
- En cas de doute sur un comportement, l'ancien front fait référence.

## Choix par défaut, à confirmer

Ces points ne viennent pas de la demande initiale :

- Next.js avec TypeScript et App Router.
- Ancien front conservé dans `frontend-legacy/` jusqu'à validation finale.
- `requirements.txt` reste la source des dépendances ; uv sert à installer et à lancer. Pas de passage à `pyproject.toml`.
- Dépendances de test séparées dans `requirements-dev.txt`.
- Configuration Docker destinée au local uniquement, pas à la production.

## Questions ouvertes

- [ ] La demande contient une phrase inachevée : « avant de créer le backend. » Y a-t-il une étape à faire avant la phase backend ?
- [ ] Y a-t-il des données PostgreSQL existantes à conserver ?
- [ ] Faut-il relier le CRUD à une page, ou seulement conserver son code ? Il n'est accessible nulle part aujourd'hui.
- [ ] `/experience`, `/projects` et `/social` sont des pages blanches : les reproduire telles quelles, ou leur faire afficher leur section ?
- [ ] Le front remplace `http://` par `https://` dans les URL d'images, ce qui les casse en local : limiter cette règle à la production ?

## Projet actuel (à remplir en phase 0)

- Technologies du front : Create React App (`react-scripts` 5), React 18.3, JavaScript, React Router 6, axios, framer-motion 11, Font Awesome 6, react-icons. Polices : Roboto (Google Fonts) et Verdana. Breakpoints : 1500, 1400, 1300, 1000, 750, 615 et 400 px.
- Framework et version Python du backend : Django 4.0 et Django REST Framework 3.15.1, Python 3.9 (image Docker), gunicorn, whitenoise. `requirements.txt` est encodé en UTF-16.
- Version de PostgreSQL : 16 (`postgres:16`, volume `postgres_data`, port local 5433).
- Gestion du schéma / migrations : migrations Django 0001 à 0018. Cinq modèles : Presentation, Experience, Education, Project, SocialLink.
- Données : `backend/db.sqlite3`, plus utilisé par `settings.py`, contient 1 présentation, 4 expériences, 4 formations, 9 projets, 5 liens. Les médias sont dans `backend/media/`. Le contenu des bases PostgreSQL (volume local, production) n'a pas été consulté.
- Authentification : aucune sur l'API, lecture comme écriture. `/admin/` utilise la session Django. `/login` appelle une route inexistante (404).
- Stockage navigateur : `localStorage.access_token` uniquement ; pas de `sessionStorage`.
- Configuration du front : `REACT_APP_API_URL` pour l'accueil ; `http://127.0.0.1:8000/` en dur dans le login et le CRUD.
- Commandes de lancement actuelles : `docker compose up --build` (front 3000, API 8000). Sans Docker : `npm start` dans `frontend/`, `python manage.py runserver` dans `backend/`.
- Captures de référence : `docs/captures-legacy/` (1440x900, 1024x768, 390x844), prises avec le contenu de `db.sqlite3`.

## Contrat d'API (à remplir en phase 0)

Préfixes `{base}` : `/get_presentation/presentation`, `/get_experience/experience`, `/get_education/education`, `/get_projects/projects`, `/get_social-links/social-links`.

### Appels émis par les pages accessibles

| Méthode | Route | Paramètres / corps | Réponse | Auth | Appelée depuis |
|---|---|---|---|---|---|
| GET | `{base}/list` (sans slash final, 5 appels en série) | aucun | 301 vers `{base}/list/`, puis 200 et un tableau JSON | aucune | `homepage.jsx` |
| POST | `http://127.0.0.1:8000/login/` | JSON `username`, `password` ; attend `access_token` | 404, route absente du backend | aucune | `userlogin.jsx` |

### Appels du CRUD (code présent, accessible depuis aucune page)

| Méthode | Route | Paramètres / corps | Réponse | Auth | Appelée depuis |
|---|---|---|---|---|---|
| GET | `{base}/list/` | aucun | 200, tableau | aucune (1) | `crud/*` |
| POST | `{base}/create/` | JSON ; multipart pour experience et presentation | 201, objet créé ; 400 si invalide | aucune (1) | `crud/*` |
| PUT | `{base}/<id>/update/` | JSON ; multipart pour presentation | 200, objet ; 400 ; 404 | aucune (1) | `crud/*` |
| DELETE | `{base}/<id>/destroy/` | aucun | 204 ; 404 | aucune | `crud/*` |
| GET | `/experience/<id>/details/` | aucun | route absente (la vraie est `{base}/<id>/details/`) | aucune | `experience-details.jsx`, `education-details.jsx` |

(1) Experience (liste, création) et presentation (liste, création, modification) envoient `Authorization: Bearer <access_token>`, que le backend ignore.

`src/components/actions/` et `reducers/` (Redux) appellent `/education/`, `/experience/`, `/project/`, `/social-link/` : routes absentes, code importé nulle part.

### Champs des réponses

- Presentation : `id, image, title, description, firstname, name, age, job`
- Experience : `id, date, imageSrc, title, location, description, status`. `date` au format AAAA-MM-JJ.
- Education : `id, date, imageSrc, title, level, location, status, description`. `date` est un texte libre.
- Project : `id, name, imageSrc, techs, github, description`
- SocialLink : `id, iconSrc, name, link`
- `status` : `ongoing` ou `terminated`. Les images sont des URL absolues ou `null`. Dans le CRUD experience, le fichier part sous la clé `image` alors que l'API attend `imageSrc` : il est ignoré.

## Inventaire du front (à remplir en phase 0)

| Écran / composant | Fonctionnalité ou animation | Comportement attendu | Migré | Testé |
|---|---|---|---|---|
| Panneau latéral | Ouverture / fermeture | Ouvert au chargement. Fermeture : `translateX(-100%)` en 0,5 s `ease`. Ouverture : même durée après 0,9 s de délai. Largeur 200 px, 170 px sous 1400 px. Sous 750 px : pastille d'icônes flottante | [ ] | [ ] |
| Panneau latéral | Boutons, dans l'ordre | Presentation, Experience, Formation, Projets, Social, puis Agent à part. Défilement doux vers la section et ancre dans l'URL ; depuis une autre page, redirection vers `/#section` | [ ] | [ ] |
| Panneau latéral | Section active | Bouton noir et point en fondu (0,4 s) selon la section au milieu de l'écran | [ ] | [ ] |
| Barre du haut | Décalage avec le panneau | `left` de 0 à 221 px (191 px sous 1400 px, 0 sous 750 px) en 0,8 s `ease` après 0,4 s | [ ] | [ ] |
| Barre du haut | Lien Accueil | Recharge `/` | [ ] | [ ] |
| Barre du haut | Interrupteur du panneau | Vert et bouton à droite = ouvert, rouge = fermé, glissement 0,3 s. Info-bulle « Panel on / off » au survol | [ ] | [ ] |
| Barre du haut | Champ de recherche | Inactif, texte « Bientôt opérationnel... », style au focus | [ ] | [ ] |
| Accueil | Décalage du contenu | Marge gauche de 221 px à 0 en 0,5 s : `ease-in` à la fermeture, `ease` à l'ouverture | [ ] | [ ] |
| Accueil | Couleur de fond au défilement | Interpolation entre les couleurs des sections, transition 0,5 s `ease-in-out` | [ ] | [ ] |
| Accueil | Erreur ou liste vide | Les cinq sections restent vides avec leur titre ; erreur en console ; pas d'indicateur de chargement | [ ] | [ ] |
| Présentation | Photo, identité, texte | Description en fondu (1 s) au premier défilement qui la rend visible | [ ] | [ ] |
| Expérience | Cartes | Apparition et disparition au défilement (0,7 s, 20 px). Survol : échelle 1,05 et ombre | [ ] | [ ] |
| Formation | Frise chronologique | Alternance droite / gauche, ligne centrale calculée, fondu 0,5 s à 50 % de visibilité | [ ] | [ ] |
| Projets | Cartes | Survol : échelle, montée, « cliquezmoi » en fondu. Image ou icône GitHub, lien dans un nouvel onglet | [ ] | [ ] |
| Réseaux sociaux | Icônes | Survol : échelle 1,05 et nom en fondu ; nom masqué sous 750 px | [ ] | [ ] |
| Pied de page | Texte | Se recentre quand le panneau se ferme (0,9 s) | [ ] | [ ] |
| /agent | Chat local | Ajoute le message côté client par le bouton Envoyer ; la touche Entrée n'envoie rien ; aucun appel réseau | [ ] | [ ] |
| /login | Formulaire | Sans style. Échec en console (404). Si `access_token` existe : « Welcome User! » et Logout | [ ] | [ ] |
| /admin et /education | Frise sans données | Affiche une carte vide | [ ] | [ ] |
| /experience, /projects, /social | Page blanche | Erreur JavaScript : la carte est rendue sans données | [ ] | [ ] |
| CRUD (5 écrans) et popups | Ajout, modification, suppression | Code présent mais relié à aucune route : non visible sur le site | [ ] | [ ] |

Aucun raccourci clavier.

## Fonctionnalités remplacées

| Ancienne | Raison | Remplacement | Différence visible |
|---|---|---|---|
| | | | |
