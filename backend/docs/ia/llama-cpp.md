# Intégration de llama.cpp

`llama-server` tourne **dans le conteneur backend**, à côté de gunicorn. Django le lance, le surveille et
l'interroge en HTTP sur `127.0.0.1:8081`. Il n'est joignable ni depuis Internet, ni depuis les autres conteneurs.

## 1. Installation dans l'image (`Dockerfile`)

```dockerfile
ARG LLAMA_BUILD=b12359
ENV PATH="/opt/llama:${PATH}"
RUN … case "$(uname -m)" in x86_64) arch=x64 ;; aarch64) arch=arm64 ;; esac \
    && urlretrieve "https://github.com/ggml-org/llama.cpp/releases/download/${LLAMA_BUILD}/llama-${LLAMA_BUILD}-bin-ubuntu-${arch}.tar.gz" \
    && tar -xzf … -C /opt/llama && llama-server --version
```

- Binaire officiel précompilé : rien n'est compilé pendant le build.
- Version figée à `b12359`, celle validée par Liquid AI pour LFM3. Pour en changer :
  `docker compose build --build-arg LLAMA_BUILD=bXXXXX`.
- `x64` ou `arm64` selon la machine qui construit l'image.
- Le build échoue si `llama-server --version` ne répond pas.
- L'image ne contient **pas** le modèle.

## 2. Lancement : `manage.py run_llm`

Lancé en arrière-plan par la commande de démarrage du conteneur.

```text
llama-server -hf LiquidAI/LFM3-1.7B-GGUF:Q4_K_M --host 127.0.0.1 --port 8081
             -c 4096 -np 1 --reasoning off -t <cœurs - 1> [--api-key <LLM_API_KEY>]
```

| Option | Raison |
|---|---|
| `-hf <LLM_MODEL>` | Téléchargé depuis Hugging Face au premier démarrage (≈ 1 Go en Q4_K_M), puis lu dans le cache |
| `--host 127.0.0.1` | Écoute seulement dans le conteneur |
| `-c 4096` | Les règles, les notes (≤ 4 500 caractères) et deux échanges y tiennent |
| `-np 1` | Une seule réponse à la fois : sans carte graphique, plusieurs en parallèle seraient toutes lentes |
| `--reasoning off` | Pas de phase de réflexion cachée : réponse plus rapide |
| `-t cœurs - 1` | Un cœur reste libre pour servir le site |

Comportement de la commande :

- **Pas de lancement** si `LLM_MODEL` est vide, si `LLM_URL` désigne une autre machine que `localhost`/`127.0.0.1`,
  ou si `llama-server` est introuvable. L'agent répond alors par extraits.
- **Cache du modèle** : `LLAMA_CACHE` et `HF_HOME` pointent vers `LLM_MODELS_DIR` (`/app/llm_models`), monté depuis
  le serveur. Une reconstruction de l'image ne retélécharge pas le modèle.
- **Pas de secrets** : llama-server démarre sans les variables `DJANGO_*` et `POSTGRES_*`.
- **Relance** : arrêt après plus de 60 s de fonctionnement → relance après 5 s ; plantages en boucle → attente doublée
  à chaque fois, jusqu'à 5 min.
- Journal préfixé par `[agent]` : `docker compose logs backend | grep "\[agent\]"`.

## 3. Appel : `llm.ask()`

API compatible OpenAI :

```text
POST {LLM_URL}/v1/chat/completions
Authorization: Bearer <LLM_API_KEY>          (seulement si la clé est définie)
```

```python
{
    'messages': [
        {'role': 'system', 'content': RULES[langue] + '\n\n<notes>\n' + notes + '\n</notes>'},
        # deux derniers échanges : user / assistant
        {'role': 'user', 'content': question},
    ],
    'temperature': 0.4, 'top_p': 0.9,     # peu d'invention
    'max_tokens': 120,                    # 1 à 3 phrases courtes
    'chat_template_kwargs': {'enable_thinking': False},
}
```

Les notes sont les passages choisis par la recherche, au format `## Titre` puis texte. Les balises `<notes>` qui
apparaîtraient dans le contenu sont retirées : une note ne peut pas fermer la balise elle-même.

### Résilience

| Situation | Comportement | Le visiteur voit |
|---|---|---|
| Une réponse est déjà en cours | Attente jusqu'à 20 s (verrou `threading.Lock`) | Un extrait, si l'attente dépasse |
| Pas de réponse en `LLM_TIMEOUT` (90 s) | `Unavailable('Modèle trop lent')` | Un extrait |
| Connexion refusée | Modèle marqué hors service 30 s (cache `llm-down`) | Un extrait, sans attendre |
| Réponse illisible | `Unavailable('Réponse illisible')` | Un extrait |

### Nettoyage de la réponse (`llm.clean`)

- gras, italique et titres Markdown retirés, guillemets autour de la réponse retirés ;
- `UNKNOWN` n'importe où → `None` : le modèle n'a pas trouvé, on passe à l'extrait ;
- réponse coupée par `max_tokens` → la dernière phrase incomplète est retirée ;
- trois phrases au plus (`MAX_SENTENCES`) : au-delà, le modèle récite ses notes ;
- espaces normalisés.

## Utiliser un modèle sur une autre machine

`LLM_URL=https://machine-gpu.example:8081` et `LLM_API_KEY=<clé>` dans `.env`. `run_llm` ne lance alors rien
localement. Le serveur distant doit exposer `/v1/chat/completions` (llama-server, vLLM, Ollama en mode OpenAI…).

## Changer de modèle

`LLM_MODEL=<dépôt Hugging Face GGUF>:<quantification>` dans `.env`, puis `docker compose up -d`. Le modèle doit
accepter `chat_template_kwargs` sans erreur et tenir dans la mémoire du serveur. Les règles de `llm.py` sont
écrites pour un petit modèle : instructions courtes et explicites.
