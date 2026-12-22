# Modèles de données

## Contenu (`professional_portfolio_app`)

| Modèle | Champs principaux | Notes |
|---|---|---|
| `Presentation` | `image`, `title`, `description`, `firstname`, `name`, `age`, `job`, `cv`, `cv_en` | `cv` (français) et `cv_en` (anglais) : PDF de 10 Mo au plus, indépendants ; un nouveau CV supprime le fichier précédent, comme « Effacer » |
| `PresentationPhoto` | `presentation`, `image`, `framing`, `watermark`, `order`, `cutout_middle`, `cutout_front` | Fond animé de l'accueil, 3 photos au plus ; découpes facultatives (PNG de même proportion) |
| `SiteColors` | `experience`, `formation`, `projets`, `social`, `project_page` | Une seule ligne ; couleurs normalisées sur six chiffres |
| `Experience` | `date`, `imageSrc`, `title`, `location`, `status`, `description` | Triées par date décroissante |
| `Education` | `date` (texte), `imageSrc`, `title`, `level`, `location`, `status`, `description` | |
| `Technology` | `name` | Étiquettes des projets |
| `Project` | `name`, `imageSrc`, `description`, `details`, `techs`, `technologies`, `github`, `deployed`, `git_repo`, `personal`, `company` | `techs` (texte) et `technologies` (étiquettes) restent synchronisés |
| `ProjectImage` | `project`, `image`, `kind`, `caption`, `order`, `width`, `height` | Galerie ; la première image sert de vignette si le projet n'en a pas |
| `SocialLink` | `iconSrc`, `name`, `link` | |
| `Translation` | `key`, `source`, `french`, `english`, `status` | Mémoire de traduction du contenu |

`Watermarked` (abstrait) : photos réduites, remises à l'endroit, sans données cachées (GPS, appareil), filigrane
`WATERMARK_TEXT` en option et droits d'auteur dans les métadonnées. Un fichier remplacé ou supprimé est effacé du
disque.

## Agent (`ai_agent_app`)

| Modèle | Champs | Notes |
|---|---|---|
| `AgentContext` | `title`, `content` (3 000 car.), `keywords`, `is_active`, `order`, `updated` | Traduit à l'enregistrement |
| `AgentSettings` | `enabled`, `use_site_content`, `question_retention_days` | Une seule ligne (`load()`) |
| `AgentQuestion` | `created`, `question`, `answer`, `outcome`, `reason`, `language`, `ip` | Journal ([Journal](ia/journal.md)) |
| `AgentConversation` | — | Proxy de `AgentQuestion` : page « Conversations par adresse IP » |

## Visiteurs (`visitors_app`)

| Modèle | Champs | Notes |
|---|---|---|
| `TrafficEvent` | `kind` (`view`, `click`, `robot`), `created`, `path`, `category`, `element`, `ip`, `device`, `referrer`, `user_agent` | Effacés après `LOG_RETENTION_DAYS` |
| `TrafficDashboard` | — | Proxy : tableau de bord du trafic |
| `BlockedAddress` | `ip`, `reason`, `automatic`, `created`, `until` | Blocage automatique : levé en réussissant le captcha ; manuel : non |

## Migrations

Dans chaque application, `migrations/`. Elles s'appliquent au démarrage du conteneur (`migrate --noinput`).
Pour en créer une après une modification de modèle :

```bash
python manage.py makemigrations <application> -n <nom_explicite>
```
