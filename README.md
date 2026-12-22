# Portfolio

Front Next.js (`frontend/`), API Django (`backend/`) et PostgreSQL, lancés en local avec Docker.
`frontend-legacy/` est l'ancien front, gardé comme référence.

## Lancement local

1. Créer le fichier de configuration, si `.env` n'existe pas déjà, et remplir les valeurs vides :

   ```bash
   cp .env.example .env
   ```

2. Construire et démarrer :

   ```bash
   docker compose up --build
   ```

| Adresse | Contenu |
|---|---|
| http://localhost:3000 | Le site |
| http://localhost:8000/admin/ | L'administration, pour modifier le contenu |
| `localhost:5433` | PostgreSQL |

Au premier démarrage, la base est vide : le contenu s'ajoute dans l'administration, avec le compte
`DJANGO_SUPERUSER_USERNAME` / `DJANGO_SUPERUSER_PASSWORD` du `.env`.

## Arrêter

```bash
docker compose down
```

Les données sont conservées dans le volume `postgres_data` et les images dans `backend/media/`.
**`docker compose down -v` efface la base de données.**

## Traduction français / anglais

Le site est en français par défaut, avec un bouton FR/EN dans la barre du haut. Les textes de l'interface sont
dans `frontend/src/lib/language.jsx`. Le contenu de la base est traduit à chaque enregistrement par un modèle
qui tourne dans le backend, sans service externe. Le modèle se télécharge tout seul au premier
démarrage, en arrière-plan. En cas d'échec, le relancer :

```bash
docker compose exec backend python manage.py download_translation_models
docker compose restart backend
```

Sans Docker, depuis `backend` :

```bash
python manage.py download_translation_models
python manage.py translate_content
```

Les traductions se corrigent dans l'administration, rubrique « Traductions ». Les termes qui reviennent souvent
peuvent être fixés dans `backend/professional_portfolio_app/translation/glossary.py`.

## Projets

Dans l'administration, chaque projet a ses technologies (étiquettes), une description détaillée et une galerie (aperçus,
diagrammes, architecture). La fiche de l'accueil montre l'essentiel : deux lignes d'étiquettes, le début de la description et la
première image (« imageSrc », sinon la première de la galerie). Le reste est sur la page du projet, `/projects/<id>`.
La « priorité » d'une technologie décide de celles qui s'affichent en premier.

## Agent IA

La page Agent répond avec LFM3 (1,7 milliard de paramètres), dans le conteneur `backend`, sans service externe. Le modèle
se télécharge au premier `docker compose up` dans `backend/llm_models/` ; suivre avec `docker compose logs -f backend`
(lignes `[agent]` et suivantes). Prévoir environ 3 Go de mémoire. En attendant, l'agent répond par des extraits du contexte.
Sans Docker, installer llama.cpp puis lancer `python manage.py run_llm` dans un second terminal.

Dans l'administration, rubrique « Agent IA » :

- **Contexte de l'agent** : les seuls faits qu'il connaît, en plus du contenu du site, et avant lui. Une fiche par sujet. Tout ce qui y est
  écrit peut être répété à un visiteur.
- **Questions posées à l'agent** : ce qui a été demandé, répondu ou refusé, et pourquoi. Utile pour compléter le contexte.
- **Réglages de l'agent** : le désactiver, ou le limiter à la table de contexte.

Le modèle travaille en anglais, où il est meilleur, et le site traduit la question et la réponse en local. Le contexte peut être
écrit en français ou en anglais : l'autre version est créée à l'enregistrement et se corrige dans « Traductions ».
Pour essayer l'agent sans passer par le site : `docker compose exec backend python manage.py try_agent "Votre question"`
(sans question, il en pose une série). Les consignes données au modèle sont dans `backend/ai_agent_app/llm.py`.

Une question passe par des filtres (détournement, tâche, sujet sensible, hors contexte) avant d'atteindre le modèle. Sa réponse
est ensuite comparée au contexte : une phrase qui contient un nombre, un nom ou un lien inconnu est retirée.
Les filtres sont dans `backend/ai_agent_app/guard.py`.

## Robots, captcha et trafic

- Le navigateur ne parle jamais à Django. Le serveur du site (Next.js) lit le contenu en interne et l'intègre à la page. Il ne relaie
  que cinq adresses précises : `/captcha/challenge`, `/captcha/verify`, `/ask`, `/visits` et les images `/media/`
  (`frontend/src/lib/server/`).
- Le captcha est calculé par le navigateur, sans service externe. Il est demandé avant la première question à l'agent, et à
  une adresse qui fait trop de requêtes ou suit le lien piège.
- Le trafic (vues, clics, adresses IP) est dans l'administration, « Tableau de bord du trafic ».
- Les journaux (trafic, questions à l'agent, connexions, historique de l'administration) sont nettoyés une fois par jour : chaque
  ligne de plus de trois mois est effacée (`LOG_RETENTION_DAYS`, 92 jours). À la main :
  `docker compose exec backend python manage.py purge_logs`.
- Avec Docker en local, toutes les visites ont l'adresse IP de la passerelle Docker.

## Reprendre le contenu de l'ancienne base SQLite

Ajoute le contenu de `backend/db.sqlite3` à la base actuelle, sans rien modifier ni créer de doublon :

```bash
docker compose run --rm -v ./backend/db.sqlite3:/app/db.sqlite3:ro backend python manage.py import_sqlite
```

Sans Docker, depuis `backend` : `python manage.py import_sqlite`.

## À savoir

- Après un changement de code, relancer avec `--build`.
- Changer `POSTGRES_PASSWORD`, `POSTGRES_USER` ou `POSTGRES_DB` n'a aucun effet sur une base déjà créée :
  PostgreSQL ne les lit qu'au premier démarrage.
- Changer `DJANGO_SUPERUSER_PASSWORD` ne modifie pas un compte existant : passer par l'administration.
- Cette configuration est prévue pour le local. Mise en ligne sur un serveur : `deploy/DEPLOIEMENT.md`.

## Lancer le backend sans Docker

Seule la base reste dans Docker. `manage.py` lit le `.env` et s'y connecte sur `localhost:5433` :

```bash
docker compose stop backend
docker compose up -d --build db
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py ensure_superuser
python manage.py runserver
```

## Tests du backend

```bash
cd backend
uv venv
uv pip install -r requirements.txt -r requirements-dev.txt
uv run --no-project pytest
```
