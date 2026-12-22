# Backend de mottelet.dev

Django 5.2 et Django REST Framework, PostgreSQL 16, Python 3.12. Le backend fait trois choses :

1. il **stocke le contenu** du portfolio (présentation, expériences, formations, projets, réseaux), modifié dans `/admin` ;
2. il **répond aux questions** posées à l'agent IA, avec un modèle de langage qui tourne sur le serveur ;
3. il **protège le site** des robots et **mesure le trafic**.

Le navigateur ne parle jamais directement à Django : le serveur Next.js lit le contenu et relaie les quelques
requêtes publiques. Django n'a pas d'adresse publique ; seule l'administration est joignable, par le VPN.

```text
Visiteur ──443──> nginx ──> Next.js (3000) ──réseau Docker──> Django (8000) ──> PostgreSQL
                                                                  └──> llama-server (127.0.0.1:8081, même conteneur)
Toi (VPN) ─443──> nginx ──> admin.mottelet.dev ─────────────────> Django /admin
```

## Applications

| Dossier | Rôle |
|---|---|
| `backend/` | Réglages, routes, vérification de santé, service des médias, accès à l'administration |
| `professional_portfolio_app/` | Contenu du site, photos, traduction du contenu, API de lecture |
| `ai_agent_app/` | Agent IA : recherche, garde-fous, modèle, journal des questions |
| `visitors_app/` | Anti-robots, captcha, trafic, géolocalisation, purge des journaux |
| `tests/` | Tests pytest (aucun accès réseau, aucun vrai modèle) |

## Ce qui tourne dans le conteneur

Au démarrage (`CMD` du `Dockerfile`), dans cet ordre :

1. `migrate`, puis `ensure_superuser` (compte décrit par `DJANGO_SUPERUSER_*`, s'il n'existe pas) ;
2. en arrière-plan : `download_translation_models` puis `translate_content`, `download_geoip`, `run_llm` ;
3. au premier plan : gunicorn (`--threads 8`), qui sert Django.

Les trois tâches de fond ne bloquent pas le site : tant que le modèle ou la traduction ne sont pas prêts,
l'agent répond par extraits de son contexte.

## Dépendances principales

| Paquet | Version | Usage |
|---|---|---|
| Django | 5.2.20 | Framework |
| djangorestframework | 3.18.3 | API |
| django-axes | 9.1.0 | Limite des connexions à `/admin` |
| django-admin-interface, django-colorfield | 0.33.2, 0.14.0 | Thème de l'administration, champs couleur |
| ctranslate2, sentencepiece | 4.9.3, 0.2.3 | Traduction locale français ↔ anglais |
| maxminddb | 3.3.0 | Lecture de la base de géolocalisation |
| pillow | 13.0.0 | Photos (réduction, filigrane) |
| gunicorn, whitenoise | 27.0.1, 6.12.0 | Serveur, fichiers statiques |
| llama.cpp (`llama-server`) | b12359 | Modèle LFM3, installé par le `Dockerfile` |

Les versions sont figées dans `requirements.txt` ; celles des tests dans `requirements-dev.txt`.

## Lire cette documentation en local

```bash
cd backend
pip install mkdocs
mkdocs serve        # http://127.0.0.1:8000
```
