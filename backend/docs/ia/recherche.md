# Recherche dans le contexte

`knowledge.py` choisit ce que le modèle a le droit de lire. Pas d'embeddings ni de base vectorielle : une recherche
par mots, avec racines et synonymes, suffisante pour un contenu de quelques dizaines de fiches.

## Sources (`collect`)

| Source | Toujours ? | Passage produit |
|---|---|---|
| `AgentContext` actives | Oui | titre de la fiche + contenu |
| `Presentation` | Si « utiliser aussi le contenu du site » | prénom, nom, âge, métier, description |
| `Experience` | idem | titre, lieu, mois et année, statut, description |
| `Education` | idem | titre, niveau, lieu, date, statut, description |
| `Project` | idem | nom, technologies, description, détails, lien GitHub |
| `SocialLink` | idem | nom, lien |

Chaque texte est pris dans la langue demandée grâce à la mémoire de traduction ([Traduction](traduction.md)).
Les mots des **deux** langues servent à trouver : une question en anglais trouve une fiche écrite en français.

Une fiche longue est **découpée** entre deux phrases en morceaux de 700 caractères au plus (`CHUNK`) : chaque
morceau peut être trouvé et lu en entier.

## Mots comparables (`words.py`)

`get_stems(texte)` : minuscules, accents retirés, découpage en mots, mots outils retirés (`STOPWORDS`, français et
anglais), réduction à la racine (`stem`). « Développeur », « développement » et « developers » se rejoignent.

`SYNONYMS` relie des idées que les visiteurs expriment autrement : loisirs/hobbies, disponibilité/start/préavis,
contrat/CDI/freelance, langues/English, télétravail/remote… Chaque ligne de `knowledge.py` est un groupe.

`TOPICS` donne des mots supplémentaires par rubrique : « études » trouve les formations, « stack » les projets.

## Score (`search`)

Pour chaque mot de la question :

- **fiche de contexte** : 10 points si le mot est dans son sujet ou ses mots-clés, sinon `1 + rareté` s'il est dans
  le texte ;
- **contenu du site** : 4 points si le mot désigne la rubrique (« projet » → Projets), plus la rareté du mot.

Deux exceptions pour les fiches de contexte :

- **précisions** (`SPECIFIERS` : préférée, meilleure, dernière, première…) : ces mots ne comptent pas dans la
  couverture, mais une fiche qui les a dans son sujet ou ses mots-clés gagne 10 points quand la question les emploie.
  « Quelle est ton expérience préférée ? » trouve la fiche « Expérience préférée ».
- **noms de rubrique** (« expérience », « projet », « travailler »…) : ils ne retiennent pas une fiche précisée si la
  question ne reprend pas sa précision. « Quelle est ta dernière expérience ? » ne trouve pas « Expérience préférée ».

La rareté vaut `2 × log(1 + nombre de passages / passages qui contiennent le mot)` : un mot présent partout compte peu.

Les fiches de contexte et le contenu du site sont classés **séparément**, pour qu'aucune source n'écarte l'autre.
Dans chacune, on garde les passages qui atteignent la moitié du meilleur score, puis les **6 meilleurs** au total.

`search` renvoie aussi la **couverture** : la part des mots de la question présents quelque part dans le contexte.

## Décision (`service.decide`)

| Condition | Suite |
|---|---|
| Couverture ≥ 0,5 et la question s'adresse à Raphaël (« tu », « ton », « Raphaël »…) | Envoyée au modèle |
| Couverture ≥ 0,65 sinon | Envoyée au modèle |
| Non couverte, mais personnelle, et il existe des fiches de contexte | Envoyée au modèle, qui ne peut répondre qu'avec elles (« Que fais-tu le week-end ? ») |
| Autres cas | Refus « Hors du contexte » |

## Notes envoyées (`complete`)

Trois parties, dans cet ordre, tant que le total reste sous **4 500 caractères** (`MAX_CONTEXT`) :

1. **Réponses de Raphaël** : les fiches de contexte trouvées ;
2. **Contenu de son site** : les passages du site trouvés ;
3. **Autres notes de Raphaël** : le reste des fiches de contexte, **seulement si rien n'a été trouvé** (question
   personnelle sans mot connu, comme « Que fais-tu le dimanche ? »). Sinon le modèle récitait toutes les fiches
   (disponibilité, lieu, contact) en réponse à une question qui n'en demandait qu'une.

Les expériences du site sont remises de la plus récente à la plus ancienne, à leur place parmi les passages.

Les règles demandent au modèle de répondre à partir de la première partie seule quand elle couvre la question. Sans
cet ordre, une fiche « Expérience préférée : BNBXTECH » arrivait après trois expériences du site, et le petit modèle
répondait avec la plus récente. Le modèle lit vite, et la fenêtre de 4 096 tokens n'est pas dépassée.

## Écrire de bonnes fiches de contexte

- **un sujet par fiche** : « Disponibilité », « Langues », « Objectifs ». Une seule grande fiche est découpée tous les
  700 caractères, au milieu des sujets ;
- **des faits, pas des consignes** : pas de « RULES », d'exemples « User: / Answer: » ni de « parle de Raphaël à la
  troisième personne ». Les règles sont dans `llm.py` ; une consigne dans une fiche les contredit et embrouille le modèle ;
- **pas de trous** : un « [rôle, dates, tâches] » laissé à remplir pousse le modèle à combler avec autre chose ;
- **à la première personne**, comme les réponses de l'agent ;
- phrases simples, à la première personne, faits vérifiables ;
- **mots-clés** : les autres mots qu'un visiteur emploierait, en français et en anglais
  (`disponible, start, notice, préavis`) ;
- rien de confidentiel : tout peut être répété mot pour mot dans un extrait.

Les questions refusées « Hors du contexte » dans le journal montrent ce qui manque.
