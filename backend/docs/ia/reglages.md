# Réglages et dépannage

## Dans l'administration

| Écran | Ce qu'on y règle |
|---|---|
| **Contexte de l'agent** (`AgentContext`) | Fiches : sujet, contenu (3 000 caractères au plus), mots-clés, active ou non, ordre |
| **Réglages de l'agent** (`AgentSettings`, une seule ligne) | Agent activé, utiliser aussi le contenu du site, conservation des questions (jours) |
| **Traductions** | Corriger la version française ou anglaise d'un texte |
| **Questions posées à l'agent**, **Conversations par adresse IP** | Lire, filtrer, purger |

## Variables d'environnement

| Variable | Par défaut | Effet |
|---|---|---|
| `LLM_MODEL` | `LiquidAI/LFM3-1.7B-GGUF:Q4_K_M` | Vide : pas de modèle, réponses par extraits (serveur de moins de 4 Go) |
| `LLM_URL` | `http://localhost:8081` (le compose fixe `http://127.0.0.1:8081`) | Autre machine : `run_llm` ne lance rien |
| `LLM_API_KEY` | vide | Clé exigée par llama-server |
| `LLM_TIMEOUT` | `90` | Secondes avant de répondre par extrait |
| `LLM_MODELS_DIR` | `<backend>/llm_models` | Cache du modèle |

Les modèles de traduction sont toujours dans `<backend>/translation_models` (`TRANSLATION_MODELS_DIR`, chemin
fixe dans `settings.py`).

## Tester sans navigateur

```bash
cd ~/professional-portfolio/deploy
sudo docker compose exec backend python manage.py try_agent                       # liste de questions types
sudo docker compose exec backend python manage.py try_agent "Quel est ton parcours ?" "Et après ?"
sudo docker compose exec backend python manage.py try_agent --english "What did you study?"
```

Pour chaque question : la réponse, le résultat, la raison et la durée. Rien n'est écrit au journal. La première
ligne indique si la traduction est installée.

## Dépannage

| Symptôme | Vérifier |
|---|---|
| Toujours des extraits, jamais de réponse du modèle | `sudo docker compose logs backend \| grep "\[agent\]"` : modèle en téléchargement, arrêté, ou `LLM_MODEL` vide |
| Réponses très lentes | `free -h`, `top` : mémoire ou processeur saturés ; passer à `LLM_MODEL=` vide ou à un serveur plus grand |
| « Absent du contexte » ou « Hors du contexte » fréquents | Fiches de contexte et mots-clés ([Recherche](recherche.md)) |
| Réponses en une seule langue | `try_agent` : traduction installée ? Sinon `download_translation_models`. Un nom abîmé à la traduction ? |
| Le bouton de langue ne change pas une réponse | Traduction refusée par le contrôle : le journal garde la réponse d'origine |
| Tout est refusé | Réglages de l'agent : activé ? Captcha et limites : voir [Sécurité](../securite.md) |

```bash
ls -lh ~/professional-portfolio/deploy/llm_models ~/professional-portfolio/deploy/translation_models
```
