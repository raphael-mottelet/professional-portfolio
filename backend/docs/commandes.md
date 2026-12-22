# Commandes

En production, depuis `~/professional-portfolio/deploy` :

```bash
sudo docker compose exec backend python manage.py <commande>
```

## Lancées automatiquement au démarrage

| Commande | Rôle |
|---|---|
| `migrate --noinput` | Applique les migrations |
| `ensure_superuser` | Crée le compte décrit par `DJANGO_SUPERUSER_*`, s'il n'existe pas |
| `download_translation_models` | Télécharge une fois les modèles de traduction `fr_en` et `en_fr` (`--force` pour recommencer) |
| `translate_content` | Traduit le contenu qui ne l'est pas encore ; garde les corrections manuelles |
| `download_geoip` | Télécharge la base de géolocalisation si elle est absente ou a plus d'un mois (`--force`) |
| `run_llm` | Lance llama-server et le relance s'il s'arrête ([llama.cpp](ia/llama-cpp.md)) |

## À la demande

| Commande | Rôle |
|---|---|
| `try_agent ["question" …] [--english]` | Pose des questions à l'agent, affiche réponse, résultat, raison, durée ; rien au journal |
| `purge_logs` | Efface les journaux plus anciens que `LOG_RETENTION_DAYS` (et les questions selon les réglages de l'agent) |
| `import_sqlite` | Copie le contenu de l'ancienne base SQLite ; ne modifie ni ne supprime rien, sans doublon si relancée |
| `createsuperuser`, `changepassword <identifiant>` | Comptes de l'administration (Django) |

## Sauvegarde et restauration

`deploy/sauvegarde.sh` : `pg_dump` de la base et archive de `media/`, gardés 14 jours dans `deploy/sauvegardes/`.

```bash
cd ~/professional-portfolio/deploy
sudo sh sauvegarde.sh
sudo docker compose stop backend frontend
sudo docker compose cp sauvegardes/base-AAAA-MM-JJ.dump db:/tmp/base.dump
sudo docker compose exec db sh -c 'pg_restore -U $POSTGRES_USER -d $POSTGRES_DB --no-owner --clean --if-exists /tmp/base.dump'
sudo docker compose up -d
```
