# Traduction

Traduction locale français ↔ anglais, sans service extérieur. Elle sert deux usages : le **contenu du site**
(bouton de langue) et les **réponses de l'agent**.

## Moteur (`professional_portfolio_app/translation/engine.py`)

- Modèles Argos Translate `fr_en` et `en_fr` (format CTranslate2 + SentencePiece), environ 80 Mo chacun.
- Téléchargés une fois par `download_translation_models` dans `TRANSLATION_MODELS_DIR` (`/app/translation_models`,
  monté depuis le serveur), puis utilisés hors ligne.
- `engine.is_available(source, cible)` : le modèle est-il installé ? `engine.translate(texte, source, cible)`.

## Contenu du site : la mémoire de traduction (`memory.py`)

Chaque texte affiché (`FIELDS` : titres, descriptions, niveaux, légendes, fiches de contexte…) a une ligne
`Translation` : `source`, `french`, `english`, `status`.

| Statut | Sens |
|---|---|
| `pending` | Pas encore traduit (modèles absents) |
| `automatic` | Traduit par le moteur ou par le glossaire |
| `manual` | Corrigé à la main dans l'administration : jamais écrasé |

- `compute(texte)` : d'abord le **glossaire** fixe (`glossary.py`, pour les textes très courts comme « Prénom »),
  puis détection de la langue, puis le moteur. Un sigle, un nom ou une année reste identique.
- Les fiches de contexte sont traduites dès leur enregistrement (signal `post_save` dans `ai_agent_app/models.py`).
- `translate_content` traduit tout ce qui ne l'est pas encore (lancé au démarrage).
- Pour corriger une traduction : **Administration > Traductions**.

## Réponses de l'agent (`service.translate_checked`)

Une traduction automatique peut abîmer un nom (« Bachelor » → « baccalauréat ») ou un terme technique
(« full-stack » → « complet »). Elle n'est affichée que si `guard.check_translation` confirme que les noms et les
nombres du texte d'origine sont toujours là.

```text
1. termes du lexique mis de côté        guard.protect_terms   « full-stack » → ZXQT0
2. traduction                           engine.translate
3. termes remis                         guard.restore_terms   ZXQT0 → « full-stack » ; « AI » → « IA »
4. contrôle                             guard.check_translation   → OK : terminé
5. sinon, noms connus du contexte       guard.protect_names   « Bachelor » → ZXQ0
   mis de côté, nouvelle traduction
6. noms puis termes remis, contrôle     → OK : terminé ; sinon : pas de traduction
```

Les repères `ZXQ…` sont recopiés tels quels par le moteur. Un repère perdu fait échouer la traduction plutôt que
d'afficher un nom manquant. Un texte rendu à l'identique n'est pas considéré comme traduit.

Sans traduction valide :

- question en français, modèle en anglais → le modèle est interrogé à nouveau, directement en français ;
- l'autre langue manque → la réponse n'existe que dans sa langue d'origine ; le bouton de langue ne la change pas.

### Lexique des termes techniques (`guard.GLOSSARY`)

`full-stack`, `back-end`/`backend`, `front-end`/`frontend`, `big data`, `DevOps`, `machine learning`,
`deep learning` : gardés tels quels, **casse d'origine conservée** (« DEVOPS » reste « DEVOPS »).
`AI` ↔ `IA` : traduits. Les sigles ne sont reconnus qu'en majuscules (« j'ai » n'est pas « IA »).

Pour ajouter un terme : une entrée dans les deux sens de `GLOSSARY`, puis un test dans `tests/test_agent.py`.
