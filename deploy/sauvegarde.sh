#!/bin/sh
# Sauvegarde quotidienne de la base et des images. Garde 14 jours. Voir DEPLOIEMENT.md.
set -eu
umask 077
cd "$(dirname "$0")"
mkdir -p sauvegardes
jour=$(date +%F)
docker compose exec -T db sh -c 'pg_dump -U $POSTGRES_USER -d $POSTGRES_DB -Fc --no-owner' > "sauvegardes/base-$jour.part"
mv "sauvegardes/base-$jour.part" "sauvegardes/base-$jour.dump"
tar -czf "sauvegardes/media-$jour.tar.gz" media
# Lisibles par le propriétaire du dossier, pour pouvoir les récupérer sur le PC
chown -R --reference=. sauvegardes
find sauvegardes -type f -mtime +14 -delete
