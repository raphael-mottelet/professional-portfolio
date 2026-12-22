FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# LFM3 : llama.cpp, version vérifiée par Liquid AI pour ce modèle (architecture choisie selon la machine)
ARG LLAMA_BUILD=b12359
ENV PATH="/opt/llama:${PATH}"
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates && rm -rf /var/lib/apt/lists/* \
    && case "$(uname -m)" in x86_64) arch=x64 ;; aarch64) arch=arm64 ;; *) echo "Architecture non prise en charge"; exit 1 ;; esac \
    && python -c "import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], '/tmp/llama.tar.gz')" \
        "https://github.com/ggml-org/llama.cpp/releases/download/${LLAMA_BUILD}/llama-${LLAMA_BUILD}-bin-ubuntu-${arch}.tar.gz" \
    && mkdir /opt/llama && tar -xzf /tmp/llama.tar.gz -C /opt/llama --strip-components=1 --no-same-owner && rm /tmp/llama.tar.gz \
    && llama-server --version

# Définir le répertoire de travail
WORKDIR /app

# Installer les dépendances avec uv
RUN pip install --no-cache-dir uv==0.11.32
COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt

# Copier le code de l'application
COPY . .

# Collecter les fichiers statiques
# (clé factice : elle ne sert qu'à cette étape et n'est pas conservée)
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput

# Utilisateur non root ; il n'écrit que dans les médias, les modèles et la base de géolocalisation
RUN useradd --create-home --uid 1000 app && mkdir -p media translation_models llm_models geoip && chown app media translation_models llm_models geoip
USER app

# Exposer le port
EXPOSE 8000

# Migrations et compte administrateur, puis en arrière-plan les traductions (modèles téléchargés la première fois),
# la base de géolocalisation (téléchargée si absente ou vieille d'un mois) et le modèle de l'agent, pendant que
# l'application démarre
# (plusieurs fils : sinon une connexion inactive bloque toutes les autres ; keep-alive plus long que celui de Next.js,
# qui réutiliserait sinon une connexion déjà fermée)
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py ensure_superuser && { (python manage.py download_translation_models; python manage.py translate_content) & python manage.py download_geoip & python manage.py run_llm & exec gunicorn --threads 8 --keep-alive 30 --bind 0.0.0.0:8000 backend.wsgi:application; }"]
