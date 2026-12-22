import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


def env_bool(name, default):
    return os.environ.get(name, str(default)).strip().lower() in ('1', 'true', 'yes', 'on')


def env_list(name, default):
    """Liste séparée par des virgules, ou la valeur par défaut si la variable est absente ou vide."""
    values = [value.strip() for value in os.environ.get(name, '').split(',') if value.strip()]
    return values or default


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    raise ImproperlyConfigured('La variable DJANGO_SECRET_KEY est absente : voir .env.example.')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env_bool('DJANGO_DEBUG', False)

# À True quand le site est servi en HTTPS, à False pour un lancement local en HTTP.
HTTPS = env_bool('DJANGO_HTTPS', True)

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', ['localhost', '127.0.0.1', 'backend', 'admin.mottelet.dev', 'mottelet.dev', 'www.mottelet.dev', '141.94.223.89'])

# En ligne, seul nom qui donne accès à /admin (réservé au VPN par nginx). Vide : tous, pour le local.
ADMIN_HOST = os.environ.get('ADMIN_HOST', '').strip().lower()

# Application definition
X_FRAME_OPTIONS = 'SAMEORIGIN'

INSTALLED_APPS = [
    "admin_interface",
    "colorfield",
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'corsheaders',
    'axes',

    'rest_framework',
    'professional_portfolio_app',
    'ai_agent_app',
    'visitors_app',
]

MIDDLEWARE = [
    'backend.admin_access.AdminHostMiddleware',  # /admin seulement sur ADMIN_HOST
    'corsheaders.middleware.CorsMiddleware',  # Added CORS middleware
    'django.middleware.common.CommonMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Added WhiteNoise middleware
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'visitors_app.logs.DailyPurgeMiddleware',  # Efface les journaux de plus de trois mois
    'visitors_app.middleware.AntiBotMiddleware',  # Réserve l'API aux navigateurs qui affichent le site
    'axes.middleware.AxesMiddleware',  # Limite les essais de connexion à /admin (toujours en dernier)
]

ROOT_URLCONF = 'backend.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'backend.wsgi.application'

# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB'),
        'USER': os.environ.get('POSTGRES_USER'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD'),
        'HOST': os.environ.get('POSTGRES_HOST', 'db'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    }
}

# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
# https://docs.djangoproject.com/en/4.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.0/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Modèles de traduction hors ligne (voir la commande download_translation_models)
TRANSLATION_MODELS_DIR = os.path.join(BASE_DIR, 'translation_models')

# CORS settings
CORS_ALLOWED_ORIGINS = env_list('CORS_ORIGINS', [
    "http://localhost:3000",
    "https://mottelet.dev",
    "https://www.mottelet.dev",
    "https://admin.mottelet.dev",
])

CORS_ALLOW_HEADERS = [
    'authorization',
    'content-type',
    'x-csrftoken',
    'x-captcha-pass',
    'x-requested-with',
]

CORS_ALLOW_ALL_ORIGINS = False
# Le front n'envoie aucun cookie : la session de /admin n'est jamais utilisable depuis un autre site.
CORS_ALLOW_CREDENTIALS = False

# CSRF settings
CSRF_TRUSTED_ORIGINS = env_list('CSRF_TRUSTED_ORIGINS', [
    'https://admin.mottelet.dev',
    'https://mottelet.dev',
    'https://www.mottelet.dev',
])

# HTTPS
SESSION_COOKIE_SECURE = HTTPS
# Une session oubliée dans un navigateur se ferme au bout de douze heures.
SESSION_COOKIE_AGE = 12 * 3600
CSRF_COOKIE_SECURE = HTTPS
if HTTPS:
    # En-tête posé par nginx (voir nginx/default.conf).
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_HSTS_SECONDS = 63072000

# Agent : adresse de llama.cpp, qui fait tourner LFM3. Vide : réponses par extraits du contexte uniquement.
LLM_URL = os.environ.get('LLM_URL', 'http://localhost:8081').rstrip('/')
LLM_API_KEY = os.environ.get('LLM_API_KEY', '')
LLM_TIMEOUT = int(os.environ.get('LLM_TIMEOUT', '90'))
# Modèle lancé par « manage.py run_llm », à côté du backend, et dossier où il est téléchargé. Vide : aucun modèle.
LLM_MODEL = os.environ.get('LLM_MODEL', 'LiquidAI/LFM3-1.7B-GGUF:Q4_K_M')
LLM_MODELS_DIR = os.environ.get('LLM_MODELS_DIR', str(BASE_DIR / 'llm_models'))

# Base de géolocalisation des adresses IP, lue sur place (voir la commande download_geoip)
GEOIP_DIR = os.environ.get('GEOIP_DIR', str(BASE_DIR / 'geoip'))

# Compteurs, captchas déjà utilisés et réponses récentes, gardés en mémoire (un seul processus gunicorn).
CACHES = {'default': {
    'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    'OPTIONS': {'MAX_ENTRIES': 50_000},
}}

# Nombre de serveurs à nous placés devant le backend (nginx : 1). Sert à trouver la vraie adresse IP du visiteur.
# À 0, l'en-tête X-Forwarded-For est ignoré : un visiteur pourrait l'inventer.
TRUSTED_PROXIES = int(os.environ.get('TRUSTED_PROXIES', '0'))

# Protection contre les robots : au-delà de cette limite par minute, le captcha est demandé.
ANTIBOT_ENABLED = env_bool('ANTIBOT_ENABLED', True)
CONTENT_REQUESTS_PER_MINUTE = int(os.environ.get('CONTENT_REQUESTS_PER_MINUTE', '120'))

# Filigrane écrit sur les photos à l'envoi, et dans leurs données cachées.
WATERMARK_TEXT = os.environ.get('WATERMARK_TEXT', '© Raphaël Mottelet')

# Journaux (trafic, questions à l'agent, connexions, historique de l'administration) : effacés après trois mois pleins.
# Les adresses IP sont des données personnelles : elles ne doivent pas être gardées indéfiniment.
LOG_RETENTION_DAYS = int(os.environ.get('LOG_RETENTION_DAYS', '92'))

# API : lecture publique, écriture réservée à un administrateur connecté à /admin.
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.SessionAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['professional_portfolio_app.permissions.IsAdminOrReadOnly'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_THROTTLE_CLASSES': ['rest_framework.throttling.AnonRateThrottle'],
    'DEFAULT_THROTTLE_RATES': {
        'anon': os.environ.get('API_ANON_RATE', '300/min'),
        'captcha': '20/min',
        'visits': '60/min',
        'agent-minute': '8/min',
        'agent-day': '80/day',
        'agent-history': '30/min',
    },
    'NUM_PROXIES': TRUSTED_PROXIES,
}

# Connexion à /admin : 5 échecs bloquent le couple identifiant + adresse IP pendant 15 minutes.
AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = [['username', 'ip_address']]
AXES_RESET_ON_SUCCESS = True

# Adresse du front, vers laquelle la racine du backend redirige.
FRONTEND_URL = os.environ.get('FRONTEND_URL', 'http://localhost:3000')

# Journaux dans la console : avec DEBUG à False, Django n'y écrit pas les erreurs 500 par défaut.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'loggers': {'django.request': {'handlers': ['console'], 'level': 'ERROR', 'propagate': False}},
}
