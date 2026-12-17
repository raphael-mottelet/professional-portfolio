# Mettre mottelet.dev en ligne sur un VPS Debian

Principe : les images Docker sont construites sur ton PC, envoyées en SSH et chargées sur le serveur. Aucun code ni compte
Docker Hub n'est nécessaire sur le VPS.

```text
Internet ──443──> nginx ──> mottelet.dev        ──> conteneur frontend (127.0.0.1:3000)
                        └─> admin.mottelet.dev  ──> conteneur backend  (127.0.0.1:8000) ──> conteneur db (aucun port)
```

`admin.mottelet.dev` sert l'administration, l'API et les images. Il faut ce second nom : le site et Django ont chacun une page `/admin`.

**Conventions.** Remplace `IP_DU_VPS` par l'adresse du serveur et `raph` par ton utilisateur. Chaque bloc indique où le lancer :
**PC** (PowerShell, dans le dossier du projet) ou **VPS** (en SSH).

## 0. Avant de commencer

- **VPS** : Debian 13, 64 bits, 4 cœurs, 8 Go de mémoire et 40 Go de disque pour être à l'aise avec l'agent. Avec 4 Go, ajoute le
  fichier d'échange de l'étape 1.6. En dessous, coupe le modèle (`LLM_MODEL=` vide) : l'agent répondra par extraits.
- **Secrets** : n'utilise sur le serveur aucun mot de passe ni clé qui a été publié dans l'historique GitHub, et révoque l'ancienne clé OpenAI.
- **DNS**, chez le gestionnaire du domaine : trois enregistrements `A` vers `IP_DU_VPS`, pour `mottelet.dev`, `www` et `admin`.
  Supprime les anciens, y compris les `AAAA` (IPv6) qui ne mènent pas à ce serveur. Vérifie depuis le **PC** :

  ```powershell
  nslookup mottelet.dev
  nslookup admin.mottelet.dev
  ```

## 1. Sécuriser le serveur (à faire en premier)

### 1.1 Mises à jour

**VPS**, avec le compte fourni par l'hébergeur (`debian` ou `root`) :

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y ufw fail2ban python3-systemd unattended-upgrades curl ca-certificates
sudo reboot
```

### 1.2 Ton utilisateur

```bash
sudo adduser raph
sudo usermod -aG sudo raph
```

### 1.3 Connexion par clé SSH

**PC** : crée une clé (avec une phrase de passe), puis envoie sa partie publique.

```powershell
ssh-keygen -t ed25519
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh raph@IP_DU_VPS "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
ssh raph@IP_DU_VPS
```

Si l'hébergeur interdit déjà les mots de passe, connecte-toi avec le compte fourni et colle la clé dans
`/home/raph/.ssh/authorized_keys` (dossier en 700, fichier en 600, propriétaire `raph`).

### 1.4 Interdire les mots de passe et root

> **Garde une fenêtre SSH ouverte** jusqu'à avoir vérifié la nouvelle connexion dans une autre. Sinon, une erreur te ferme la porte.

**VPS** :

```bash
sudo tee /etc/ssh/sshd_config.d/00-securite.conf <<'EOF'
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowUsers raph
MaxAuthTries 3
X11Forwarding no
EOF
sudo sshd -t && sudo systemctl reload ssh
```

Le `00-` compte : SSH garde la première valeur lue, et certains hébergeurs ajoutent un fichier `50-` qui autorise les mots de passe.
Vérifie depuis le **PC**, dans une **nouvelle** fenêtre :

```powershell
ssh raph@IP_DU_VPS
ssh -o PubkeyAuthentication=no raph@IP_DU_VPS    # doit répondre « Permission denied »
```

### 1.5 Pare-feu, blocage des attaques, correctifs automatiques

**VPS** :

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

sudo tee /etc/fail2ban/jail.local <<'EOF'
[DEFAULT]
bantime = 1h
findtime = 10m
maxretry = 5

[sshd]
enabled = true
backend = systemd
EOF
sudo systemctl enable fail2ban && sudo systemctl restart fail2ban

sudo dpkg-reconfigure -plow unattended-upgrades    # répondre Oui
```

> **Docker contourne ufw** : un port publié par un conteneur est ouvert à tout Internet, même si ufw le bloque. Dans
> `docker-compose.yml`, les ports commencent donc par `127.0.0.1:` et la base n'en publie aucun. Ne retire jamais ce préfixe.

Si ton hébergeur propose un pare-feu dans son interface, n'y ouvre aussi que 22, 80 et 443.

### 1.6 Fichier d'échange (moins de 8 Go de mémoire)

```bash
sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

**Contrôle** : `sudo ufw status`, `sudo fail2ban-client status sshd`, `free -h`.

## 2. Installer Docker

**VPS**, depuis le dépôt officiel :

```bash
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/debian
Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo docker run --rm hello-world
mkdir -p ~/portfolio/media ~/portfolio/translation_models ~/portfolio/llm_models
```

Les commandes Docker gardent `sudo` : ajouter ton compte au groupe `docker` reviendrait à lui donner les droits root sans mot de passe.

## 3. Construire et envoyer les images

Les images `db` et `backend` sont les mêmes que sur ton PC. **Celle du front doit être reconstruite** : l'adresse de l'API y est
inscrite, et la tienne contient `http://localhost:8000`. `deploy/docker-compose.yml` s'en charge.

Vérifie d'abord le processeur du serveur avec `uname -m` (**VPS**). `x86_64` : rien à faire. `aarch64` : ajoute avant le `build`
`$env:DOCKER_DEFAULT_PLATFORM="linux/arm64"` (construction bien plus lente).

**PC** :

```powershell
docker compose -f deploy/docker-compose.yml build
docker save -o deploy/envoi/images.tar portfolio-db portfolio-backend portfolio-frontend
scp deploy/envoi/images.tar deploy/docker-compose.yml deploy/.env.example deploy/sauvegarde.sh nginx/mottelet.dev.conf raph@IP_DU_VPS:portfolio/
```

Les images ne contiennent ni `.env`, ni contenu, ni modèle d'IA : seulement le code et ses dépendances. Les modèles (environ 1,3 Go)
se téléchargeront seuls sur le serveur.

## 4. Envoyer le contenu

**PC** : la base, sans le trafic ni les connexions enregistrés en local, puis les images du site.

```powershell
docker compose up -d db
docker compose exec db sh -c 'pg_dump -U $POSTGRES_USER -d $POSTGRES_DB -Fc --no-owner --exclude-table-data=visitors_app_* --exclude-table-data=ai_agent_app_agentquestion --exclude-table-data=axes_* --exclude-table-data=django_session -f /tmp/portfolio.dump'
docker compose cp db:/tmp/portfolio.dump deploy/envoi/portfolio.dump
scp deploy/envoi/portfolio.dump raph@IP_DU_VPS:portfolio/
scp -r backend/media raph@IP_DU_VPS:portfolio/
```

## 5. Configurer et démarrer

**VPS** :

```bash
cd ~/portfolio
cp .env.example .env && chmod 600 .env
openssl rand -hex 24    # mot de passe PostgreSQL
openssl rand -hex 50    # DJANGO_SECRET_KEY
nano .env               # remplir toutes les valeurs vides
sudo chown -R 1000:1000 media translation_models llm_models    # l'utilisateur du conteneur

sudo docker load -i images.tar && rm images.tar
sudo docker compose up -d db
sudo docker compose cp portfolio.dump db:/tmp/portfolio.dump
sudo docker compose exec db sh -c 'pg_restore -U $POSTGRES_USER -d $POSTGRES_DB --no-owner --clean --if-exists /tmp/portfolio.dump'
sudo docker compose up -d
sudo docker compose ps    # les trois services doivent passer « healthy »
```

Si la restauration répond que la base n'est pas prête, attends dix secondes et relance cette ligne. Le compte admin de ton PC arrive
avec la base : change tout de suite son mot de passe.

```bash
sudo docker compose exec backend python manage.py changepassword TON_IDENTIFIANT
```

## 6. nginx et HTTPS

Le `.dev` est particulier : les navigateurs refusent de l'ouvrir en HTTP. Rien ne s'affichera avant la fin de cette étape.

**VPS** :

```bash
sudo apt install -y nginx certbot
sudo certbot certonly --webroot -w /var/www/html \
  -d mottelet.dev -d www.mottelet.dev -d admin.mottelet.dev \
  --deploy-hook "systemctl reload nginx"

sudo cp ~/portfolio/mottelet.dev.conf /etc/nginx/sites-available/mottelet.dev
sudo ln -s /etc/nginx/sites-available/mottelet.dev /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
sudo certbot renew --dry-run    # le renouvellement automatique fonctionne
```

- **Certbot échoue** : le DNS ne mène pas encore au serveur, ou le port 80 est fermé.
- **« unknown directive "http2" »** (Debian 12) : suis le commentaire dans le fichier.
- **« Address family not supported »** (serveur sans IPv6) : retire les lignes `listen [::]`.

## 7. Vérifier

- [ ] https://mottelet.dev affiche le contenu et les photos, https://www.mottelet.dev y redirige.
- [ ] https://admin.mottelet.dev/admin/ accepte ton compte et affiche **ta vraie adresse IP** dans le tableau de bord du trafic.
- [ ] Une question à l'agent obtient une réponse (`sudo docker compose logs -f backend` montre le téléchargement du modèle).
- [ ] Depuis le **PC**, `curl.exe -m 5 http://IP_DU_VPS:8000` et `:3000` échouent : rien n'est joignable sans passer par nginx.
- [ ] Après `sudo reboot`, le site revient seul.
- [ ] https://www.ssllabs.com/ssltest/ donne A ou mieux.

## 8. Sauvegardes

**VPS** : chaque nuit à 4 h, la base et les images, gardées 14 jours.

```bash
sudo sh ~/portfolio/sauvegarde.sh && ls -lh ~/portfolio/sauvegardes
echo "0 4 * * * root sh /home/raph/portfolio/sauvegarde.sh" | sudo tee /etc/cron.d/portfolio
```

Une sauvegarde qui reste sur le serveur disparaît avec lui. Récupère-la régulièrement depuis le **PC** :

```powershell
scp -r raph@IP_DU_VPS:portfolio/sauvegardes deploy/envoi/
```

Pour restaurer : `sudo docker compose stop backend`, puis les lignes `cp` et `pg_restore` de l'étape 5 avec le fichier voulu, puis `sudo docker compose up -d`.

## 9. Publier une nouvelle version

**PC** :

```powershell
docker compose -f deploy/docker-compose.yml build
docker save -o deploy/envoi/images.tar portfolio-db portfolio-backend portfolio-frontend
scp deploy/envoi/images.tar raph@IP_DU_VPS:portfolio/
```

**VPS** :

```bash
cd ~/portfolio && sudo sh sauvegarde.sh
sudo docker load -i images.tar && rm images.tar
sudo docker compose up -d
sudo docker image prune -f
```

La base se met à jour seule au démarrage. Pour la seule partie front, remplace les trois noms par `portfolio-frontend`.

Le contenu se modifie ensuite directement sur https://admin.mottelet.dev/admin/. **Ne refais pas l'étape 4** après la mise en
ligne : elle remplacerait le contenu du serveur par celui de ton PC.

`docker compose down` conserve les données ; `docker compose down -v` les **efface**.
