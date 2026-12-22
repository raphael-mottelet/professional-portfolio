# Agent IA : fonctionnement

L'agent répond au nom de Raphaël, **uniquement** à partir de ce qui est écrit dans l'administration. Tout est
local : le modèle (LFM3, 1,7 milliard de paramètres) tourne sur le serveur avec llama.cpp, la traduction aussi.
Aucune question n'est envoyée à un service extérieur.

Principe : **le modèle ne décide jamais seul.** Une question hors cadre ne lui est pas envoyée, et une réponse
qui contient un fait absent du contexte n'est pas affichée. Chaque échec mène à un refus ou à un extrait, jamais
à une réponse libre.

## Fichiers

| Fichier | Rôle |
|---|---|
| `views.py` | `AskView` : captcha, limites, validation de la question |
| `service.py` | Chemin complet d'une question (`answer`, `decide`, `generate`), traduction de la réponse |
| `knowledge.py` | Passages autorisés et recherche dans ces passages |
| `guard.py` | Filtres avant le modèle, contrôle après, protection des noms et termes à la traduction |
| `llm.py` | Règles envoyées au modèle, appel à llama-server, nettoyage de la réponse |
| `words.py` | Mots comparables : sans accents ni majuscules, réduits à leur racine, mots outils retirés |
| `models.py` | Fiches de contexte, réglages, journal des questions |
| `management/commands/run_llm.py` | Lance et surveille llama-server |
| `management/commands/try_agent.py` | Pose des questions en ligne de commande, sans rien écrire au journal |

## Trajet d'une question

```text
POST /agent/ask/  {"question": "...", "language": "fr"}       (relayé par Next.js)
│
├─ AskView ─ captcha valide ? 8 questions/min, 80/jour, 300 caractères au plus
│
└─ service.answer()
   ├─ agent désactivé ?                         → message fixe
   ├─ decide()
   │   ├─ salutation                            → message fixe (« Bonjour ! Posez-moi… »)
   │   ├─ « es-tu une IA ? »                    → réponse honnête fixe
   │   ├─ guard.check_question()                → refus (détournement, tâche, avis, sensible…)
   │   ├─ « Mais encore ? »                     → reprend le sujet précédent
   │   ├─ knowledge.search()                    → passages utiles + part des mots connus
   │   │   └─ sujet inconnu                     → refus « Hors du contexte »
   │   ├─ réponse en cache (1 h) ?              → la réutilise
   │   └─ generate()
   │       ├─ llm.ask() → guard.check_answer()  → réponse vérifiée
   │       ├─ traduction contrôlée              → réponse dans les deux langues
   │       └─ modèle absent, lent, ou réponse rejetée → extrait des fiches trouvées
   ├─ mémorise le sujet et les 2 derniers échanges (30 min)
   └─ AgentQuestion : question, réponse, résultat, raison, langue, adresse IP
```

Réponse de l'API :

```json
{"answer": "texte dans la langue demandée", "translations": {"fr": "…", "en": "…"}}
```

`translations` contient les deux langues quand la traduction a réussi. Le front affiche celle du bouton de langue.

## Les trois résultats possibles

| `outcome` | Libellé | Quand |
|---|---|---|
| `model` | Réponse de l'agent | Le modèle a répondu et la réponse a passé le contrôle |
| `excerpt` | Extrait du contexte | Salutation, question « es-tu une IA ? », modèle indisponible ou réponse rejetée |
| `refused` | Refusée | Détournement, tâche, avis, sujet sensible, sujet absent du contexte |

La colonne **raison** du journal dit pourquoi (« Tentative de détournement », « Modèle injoignable »,
« Nom absent du contexte : Kubernetes »…).

## Langue de travail du modèle

LFM3 est meilleur en anglais. Quand les deux modèles de traduction sont installés et que la question est en
français :

1. la question est traduite en anglais ;
2. le modèle lit les notes **en anglais** et répond en anglais ;
3. la réponse est traduite en français, avec contrôle ([Traduction](traduction.md)) ;
4. si la traduction abîme un nom ou un nombre, le modèle est interrogé à nouveau, directement en français.

Sans traduction installée, le modèle lit et répond dans la langue de la question.

## Mémoire de la conversation

Les deux derniers échanges et le sujet en cours sont gardés **côté serveur**, 30 minutes, sous une clé tirée de
l'adresse IP du visiteur : la conversation reprend après un rechargement ou dans un nouvel onglet. Le navigateur n'envoie que la question : il ne peut pas inventer un faux message de
l'agent pour influencer la suite.

Une question sans sujet (« Et en quelle année ? ») reprend le sujet précédent.

## Historique affiché au visiteur

À l'ouverture de l'agent, le site demande `GET /ask/history` (relayé vers `/agent/history/`) : les 20 derniers échanges
enregistrés au journal pour la même adresse IP, dans l'ordre, avec leurs deux langues (champ `translations`). Ils
disparaissent avec le journal. Pas de captcha pour les lire : on ne voit que ceux de sa propre adresse.

Limite assumée : des personnes derrière la même adresse IP (entreprise, wifi public) voient les échanges des unes et
des autres. La page `/mentions-legales` le signale.
