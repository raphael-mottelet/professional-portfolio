# Journal des questions

Chaque question passée par `service.answer` crée une ligne `AgentQuestion`.

| Champ | Contenu |
|---|---|
| `created` | Date |
| `question` | Texte du visiteur, 300 caractères au plus |
| `answer` | Réponse affichée, dans la langue de la question (la traduction n'est pas gardée) |
| `outcome` | `model`, `excerpt` ou `refused` |
| `reason` | Pourquoi (refus, extrait, phrase retirée) |
| `language` | `fr` ou `en` |
| `ip` | Adresse du visiteur ; vide pour les questions enregistrées avant l'ajout du champ |
| `translations` | Réponse en français et en anglais, pour l'historique réaffiché au visiteur ; vide avant l'ajout du champ |

Le visiteur retrouve ses 20 derniers échanges, par adresse IP ([Fonctionnement](index.md#historique-affiche-au-visiteur)). L'identité du visiteur n'est pas gardée.

## Lire le journal

- **Administration > Questions posées à l'agent** : liste filtrable par résultat, langue, date ; recherche par
  question, réponse ou adresse IP.
- **Administration > Conversations par adresse IP** (proxy `AgentConversation`) : une carte par adresse, avec la
  ville, le nombre de questions et de refus, puis les échanges dans l'ordre. Période : aujourd'hui, 7, 30, 90 jours ;
  500 questions au plus. Liens vers les questions et le trafic de l'adresse.

## Effacement

| Mécanisme | Effet |
|---|---|
| Automatique, une fois par jour (`DailyPurgeMiddleware`, ou `purge_logs`) | Supprime les questions plus anciennes que **Réglages de l'agent > Conservation des questions** (92 jours par défaut, plafonné par `LOG_RETENTION_DAYS`) |
| Bouton « Purger les conversations » | Supprime toutes les questions, après confirmation ; réservé aux comptes qui ont le droit de supprimer |

Une question est liée à une adresse IP, donc à une donnée personnelle : une conservation courte et une mention
dans la politique de confidentialité du site sont conseillées.

## Cache

| Clé | Contenu | Durée |
|---|---|---|
| `agent:<empreinte>` | Résultat pour une question, un historique, une langue et un contexte donnés | 1 h |
| `agent-history:<empreinte de l'adresse IP>` | Sujet et 2 derniers échanges | 30 min |
| `llm-down` | Modèle injoignable | 30 s |

Le cache est en mémoire du processus (`LocMemCache`) : il se vide au redémarrage du conteneur. Une modification
des fiches change l'empreinte du contexte, donc la réponse est recalculée.
