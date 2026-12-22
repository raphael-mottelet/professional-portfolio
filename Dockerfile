# Base de données PostgreSQL (même version majeure qu'avant)
FROM postgres:16

# Scripts joués une seule fois, quand le volume de données est vide
COPY db/init/ /docker-entrypoint-initdb.d/
