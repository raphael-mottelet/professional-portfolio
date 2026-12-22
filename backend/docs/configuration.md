# Configuration

Toute la configuration vient des variables d'environnement (`deploy/.env` en production, jamais dans Git).

## Django

| Variable | Défaut | Rôle |
|---|---|---|
| `DJANGO_SECRET_KEY` | — (obligatoire) | Signatures, sessions, captcha |
| `DJANGO_DEBUG` | `False` | Mode débogage |
| `DJANGO_HTTPS` | `True` | Cookies sécurisés, HSTS, redirection HTTPS ; `False` en local |
| `DJANGO_ALLOWED_HOSTS` | liste du code | Noms acceptés ; production : `admin.mottelet.dev,backend,localhost` |
| `ADMIN_HOST` | vide | Seul nom sur lequel `/admin` existe |
| `CORS_ORIGINS` | liste du code | Origines du site autorisées |
| `CSRF_TRUSTED_ORIGINS` | liste du code | Origines de confiance pour les formulaires de l'administration |
| `FRONTEND_URL` | `http://localhost:3000` | Redirection de `/` |
| `TRUSTED_PROXIES` | `0` | Serveurs devant Django dont on lit `X-Forwarded-For` |
| `DJANGO_SUPERUSER_USERNAME`, `_EMAIL`, `_PASSWORD` | vides | Compte créé au premier démarrage |

## Base de données

| Variable | Défaut |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | — |
| `POSTGRES_HOST` | `db` |
| `POSTGRES_PORT` | `5432` |

## Agent IA

| Variable | Défaut | Rôle |
|---|---|---|
| `LLM_MODEL` | `LiquidAI/LFM3-1.7B-GGUF:Q4_K_M` | Vide : pas de modèle |
| `LLM_URL` | `http://localhost:8081` | Adresse de llama-server |
| `LLM_API_KEY` | vide | Clé de llama-server |
| `LLM_TIMEOUT` | `90` | Secondes |
| `LLM_MODELS_DIR` | `<backend>/llm_models` | Cache du modèle |

## Protection et journaux

| Variable | Défaut | Rôle |
|---|---|---|
| `ANTIBOT_ENABLED` | `True` | Anti-robots |
| `CONTENT_REQUESTS_PER_MINUTE` | `120` | Lectures de contenu par minute avant captcha |
| `API_ANON_RATE` | `300/min` | Limite générale de l'API |
| `LOG_RETENTION_DAYS` | `92` | Durée de conservation des journaux |
| `WATERMARK_TEXT` | `© Raphaël Mottelet` | Filigrane des photos |
| `GEOIP_DIR` | `<backend>/geoip` | Base de géolocalisation |

## Chemins fixes

| Réglage | Chemin |
|---|---|
| `MEDIA_ROOT` | `<backend>/media` |
| `STATIC_ROOT` | `<backend>/staticfiles` (rempli par `collectstatic` au build) |
| `TRANSLATION_MODELS_DIR` | `<backend>/translation_models` |

En production, `media`, `translation_models`, `llm_models` et `geoip` sont des dossiers du serveur montés dans le
conteneur (`deploy/docker-compose.yml`), appartenant à l'utilisateur 1000.

## Limites de l'API (`REST_FRAMEWORK`)

| Portée | Limite |
|---|---|
| `anon` | `API_ANON_RATE` |
| `captcha` | 20/min |
| `visits` | 60/min |
| `agent-minute` | 8/min |
| `agent-day` | 80/jour |

Compteurs en mémoire (`LocMemCache`) : un seul processus gunicorn, compteurs remis à zéro au redémarrage.
