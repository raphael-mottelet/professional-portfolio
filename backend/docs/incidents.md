# Incidents

## 22/12/2026 — Le site ne reçoit plus le contenu du backend

### Symptôme

Après le commit `982bd8ff`, le site n'affiche plus le contenu (expériences, projets…). Le serveur Next.js journalise
`Contenu indisponible : get_presentation/presentation : 500`. L'administration plante aussi sur les projets et la
présentation.

### Cause

La livraison de la documentation MkDocs a été préparée dans un dossier temporaire qui contenait encore des fichiers
d'une session précédente, datés du 17/12. L'archive envoyée contenait donc, en plus de `docs/` et `mkdocs.yml`,
d'anciennes versions de six fichiers du backend, qui ont remplacé les bonnes à l'extraction :

| Fichier | Effet |
|---|---|
| `professional_portfolio_app/models.py` | Champs `cv`, `deployed`, `git_repo`, `personal`, `company` et tri des expériences supprimés |
| `professional_portfolio_app/admin.py` | Cases du filtre des projets retirées de l'administration |
| `backend/urls.py`, `views.py`, `migrations/0028_site_colors.py`, `tests/test_colors.py` | Identiques aux versions en place : aucun effet |

Le déplacement de `frontend/src/lib/` n'y est pour rien : il a été commité dans le même `982bd8ff`, d'où la confusion.

Pourquoi le contenu n'arrive plus : les serializers (`serializers.py`) demandent encore les champs `cv` et `deployed`,
qui n'existent plus dans les modèles. Django lève une erreur à chaque lecture de liste et répond 500. Le front ne peut
pas afficher une page à moitié remplie : il considère que le backend est indisponible.

### Correctif

`models.py` et `admin.py` remis dans leur état du commit `76f9fbd0`, sans autre modification. Vérifié : aucune
migration manquante (`makemigrations --check`), 335 tests passent.

Sur le VPS, après le push :

```bash
cd ~/professional-portfolio && git pull
cd deploy && sudo docker compose up -d --build backend
```

La base n'a pas été touchée : aucune migration n'a été créée ni appliquée pendant l'incident, les colonnes et les
données (CV, cases des projets) sont restées en place.

### Pour que ça ne se reproduise pas

- Préparer chaque livraison dans un dossier **vide**, créé pour l'occasion, et vérifier la liste des fichiers de
  l'archive avant de l'envoyer.
- Avant de commiter, relire `git status` : un fichier du backend modifié alors que seul le front ou la documentation
  devait changer est un signal d'alerte.
- `pytest` attrape ce cas : `test_contract.py` vérifie les champs renvoyés par l'API.
