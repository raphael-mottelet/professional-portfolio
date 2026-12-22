# Administration

`/admin`, seulement sur `ADMIN_HOST` (`admin.mottelet.dev`), joignable par le VPN. Thème `django-admin-interface`.
Tout le contenu du site se modifie ici ; le front n'a ni connexion ni formulaire d'édition.

## Contenu du site

| Écran | Particularités |
|---|---|
| **Présentation** | Champ unique pour ajouter jusqu'à 3 photos au fond animé (sélection multiple), filigrane en option ; les photos envoyées se réordonnent, se recadrent et se retirent en bas de page ; champs **CV en français** et **CV en anglais** (PDF), un bouton de téléchargement par CV envoyé |
| **Couleurs du site** | Couleurs de fond par section ; « expériences » vide reprend la couleur extraite de la dernière photo |
| **Expériences**, **Formations**, **Réseaux** | Formulaires standards |
| **Projets** | Étiquettes de technologies (saisie rapide par virgules ou recherche), galerie d'images (type, légende, ordre, filigrane), cases du filtre (déployé, repo Git, personnel, entreprise), modifiables aussi depuis la liste |
| **Technologies** | Étiquettes, avec recherche |
| **Traductions** | Versions française et anglaise de chaque texte ; une correction passe en statut « Corrigée à la main » et n'est plus écrasée |

Photos (`photos.py`) : JPEG léger pour les photos, WebP pour la galerie (PNG sans perte pour les captures et
diagrammes), orientation corrigée, métadonnées retirées. 25 Mo au plus par photo, 5 Mo pour les images simples.

## Agent IA

**Contexte de l'agent**, **Réglages de l'agent**, **Questions posées à l'agent**, **Conversations par adresse IP** :
voir [Réglages et dépannage](ia/reglages.md) et [Journal](ia/journal.md).

## Trafic

**Tableau de bord du trafic**, **Événements (détail)**, **Adresses bloquées** : voir [Trafic](trafic.md).

## Connexion

- 5 échecs bloquent le couple identifiant + adresse IP pendant 15 minutes (`django-axes`) ;
- session fermée au bout de 12 heures ;
- compte créé au premier démarrage par `ensure_superuser` si `DJANGO_SUPERUSER_*` est renseigné, sinon :

```bash
sudo docker compose exec backend python manage.py createsuperuser
sudo docker compose exec backend python manage.py changepassword <identifiant>
```
