# Trafic et carte des visiteurs

## Collecte

Le site envoie des lots d'événements à `POST /visits/` (pages vues et clics, 20 par envoi au plus). Le backend
enregistre une ligne `TrafficEvent` par événement, avec l'adresse IP, le type d'appareil et le seul **nom du site**
d'où vient le visiteur. Les moteurs de recherche ne sont pas comptés ; un navigateur piloté est enregistré comme
robot. L'anti-robots enregistre lui-même ses refus (`kind = robot`).

## Tableau de bord (Administration > Tableau de bord du trafic)

Période : aujourd'hui, 7, 30 ou 90 jours.

- tuiles : pages vues, visiteurs (couples adresse + navigateur), clics, robots refusés ;
- graphiques des vues et des clics par jour ;
- classements : éléments cliqués, pages vues, sites d'origine ;
- **carte des visiteurs** ;
- adresses IP récentes, avec bouton « Bloquer » ;
- derniers événements ;
- **actions par adresse IP** : 300 dernières actions, dans l'ordre ou classées par adresse ;
- bouton **« Purger les journaux de visite »** (après confirmation ; les adresses bloquées sont conservées).

## Carte et géolocalisation (`visitors_app/geo.py`)

- Base **DB-IP « IP to City Lite »** (licence CC BY 4.0, mention affichée sous la carte), lue sur place avec
  `maxminddb` : aucune adresse n'est envoyée à un service extérieur.
- Téléchargée par `download_geoip` au démarrage dans `GEOIP_DIR` (`/app/geoip`, monté depuis le serveur), si elle
  est absente ou a plus de 32 jours ; essaie le mois en cours puis le précédent ; un fichier illisible ne remplace
  jamais une base qui fonctionne.
- `geo.locate(ip)` : ville, pays, latitude, longitude, ou `None` pour une adresse privée (VPN, réseau local),
  inconnue, ou si la base est absente.
- Fond de carte : pays Natural Earth (domaine public) en SVG, projection équirectangulaire 1000 × 500, intégré à la
  page (`templates/admin/visitors_app/world-countries.html`) ; aucune tuile chargée depuis Internet.
- Un point par lieu (arrondi à 0,1°), rayon selon le nombre d'adresses ; survol : lieu, adresses, actions.

## Blocage

- **Bloquer** depuis le tableau de bord, ou l'action « Bloquer les adresses IP sélectionnées » dans les événements ;
  l'adresse de l'administrateur qui clique n'est jamais bloquée.
- **Administration > Adresses bloquées** : raison, date de fin facultative ; un blocage manuel ne se lève pas par
  le captcha.

## Effacement

| Mécanisme | Effet |
|---|---|
| `DailyPurgeMiddleware` (une fois par jour, au premier passage) ou `purge_logs` | Événements, questions à l'agent, tentatives de connexion et historique de l'administration de plus de `LOG_RETENTION_DAYS` |
| Bouton « Purger les journaux de visite » | Tous les événements |
