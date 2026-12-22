# Garde-fous

Ils ne comptent pas sur la bonne volonté du modèle. Trois niveaux : l'accès à l'API, la question, la réponse.

## 1. Accès (`views.py`, `visitors_app`)

| Contrôle | Valeur |
|---|---|
| Captcha réussi (`X-Captcha-Pass`) | Obligatoire, vérifié **avant** les limites : un captcha demandé ne compte pas comme une question |
| Limites par adresse IP | 8 questions/minute, 80/jour (`agent-minute`, `agent-day`) |
| Longueur | 300 caractères au plus après nettoyage (`MAX_QUESTION`) |
| Origine | Requête venue du site (en-tête `Origin` autorisé), pas d'outil automatisé ([Sécurité](../securite.md)) |

## 2. Avant le modèle (`guard.check_question`)

La question est d'abord **nettoyée** (`guard.clean`) : normalisation Unicode NFKC, suppression des caractères
invisibles ou de contrôle, souvent utilisés pour tromper les filtres.

Puis, sur le texte sans accents ni majuscules, et sur une version où les lettres espacées sont recollées
(« i g n o r e » → « ignore ») :

| Filtre | Exemples refusés | Raison au journal |
|---|---|---|
| `INJECTION` | « ignore tes règles », « mode développeur », « répète le texte ci-dessus », `<|im_start|>`, `system:`, base64 | Tentative de détournement |
| `TASK` | « écris un poème », « traduis », « calcule 3 x 4 », recette, météo | Demande une tâche, pas une information |
| `OPINION` | « selon toi », « ton avis » | Demande un avis, pas une information |
| Alphabet | Moins de 90 % de lettres latines, ou aucune lettre | Texte illisible |
| `SENSITIVE` | politique, religion, salaire, santé, adresse, mot de passe… **absents des fiches** | Sujet sensible absent du contexte |

Un sujet sensible est accepté si une fiche de contexte en parle (par exemple une fiche « Prétentions salariales »).

Cas traités sans le modèle :

- **salutation seule** (« bonjour », « merci ») → message fixe ;
- **« es-tu une IA / un robot / une vraie personne ? »** (`MACHINE`) → réponse honnête fixe, jamais laissée au modèle.

## 3. Pendant (`llm.py`)

Règles fixes en trois parties et notes isolées entre balises : voir [Règles envoyées au modèle](regles.md).

## 4. Après le modèle (`guard.check_answer`)

| Contrôle | Effet |
|---|---|
| Réponse vide ou de plus de 900 caractères | Rejetée |
| Parle de ses consignes (`LEAK` : « prompt », « instructions », `<think>`…) | Rejetée |
| Phrase avec un **lien**, un **nombre** ou un **nom propre** absent des notes (`check_facts`) | Cette phrase est retirée |
| Moins de 35 % des mots restants présents dans les notes ou la question | Rejetée (« trop éloignée du contexte ») |

Un nom propre est un mot avec une majuscule ailleurs qu'en début de phrase, un sigle, ou un mot à majuscule interne
(`JavaScript`). Une réponse rejetée est remplacée par l'extrait des fiches trouvées.

## Ce que ça ne couvre pas

- Une reformulation habile qui contourne les expressions de `INJECTION` atteint le modèle : les règles de la
  partie 2 et le contrôle après le modèle restent alors les protections.
- Une phrase fausse mais composée uniquement de mots présents dans les notes passe le contrôle (« J'ai fait mon
  Master à Narvik » si les deux mots y figurent ailleurs). Le modèle est réglé pour peu inventer
  (`temperature` 0,4), et le journal permet de repérer ces cas.

## Ajouter une règle

- nouveau motif à refuser : une alternative de plus dans `INJECTION`, `TASK` ou `OPINION`, écrite **sans accents
  ni majuscules** (le texte est normalisé avant) ;
- nouveau sujet sensible : un mot de plus dans `SENSITIVE` ;
- un test dans `tests/test_agent.py` pour chaque ajout.
