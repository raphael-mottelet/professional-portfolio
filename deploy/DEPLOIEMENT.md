# Mettre mottelet.dev en ligne sur un VPS Debian

Principe : les images Docker sont construites sur ton PC, envoyées en SSH et chargées sur le serveur. Aucun code ni compte
Docker Hub n'est nécessaire sur le VPS.

```text
Tout Internet ──443──> nginx ──> mottelet.dev ──> conteneur frontend ──réseau interne──> conteneur backend ──> conteneur db
Toi, par VPN  ──443──> nginx ──> admin.mottelet.dev ──────────────────────────────────> (administration Django)
```

Ce qui est ouvert au public : le site, et rien d'autre. Django (API et administration) n'a **aucune adresse publique** : le serveur du
site l'interroge à l'intérieur de Docker. L'administration et SSH ne répondent qu'à travers un VPN WireGuard, gratuit et installé sur
ton propre serveur.

**Conventions.** Remplace `IP_DU_VPS` par l'adresse du serveur et `raph` par ton utilisateur. Chaque bloc indique où le lancer :
**PC** (PowerShell, dans le dossier du projet) ou **VPS** (en SSH).

## 0. Avant de commencer

- **VPS** : Debian 13, 64 bits. Minimum 2 cœurs et 4 Go de mémoire, avec le fichier d'échange de l'étape 1.5 (agent lent).
  Conseillé : 4 cœurs et 8 Go. En dessous, coupe le modèle (`LLM_MODEL=` vide) : l'agent répondra par extraits.
- **Secrets** : n'utilise sur le serveur aucun mot de passe ni clé qui a été publié dans l'historique GitHub, et révoque l'ancienne clé OpenAI.
- **DNS**, chez le gestionnaire du domaine : trois enregistrements `A` vers `IP_DU_VPS`, pour `mottelet.dev`, `www` et `admin`.
  Celui d'`admin` ne sert qu'à obtenir le certificat HTTPS : hors du VPN, cette adresse ne répond pas. Supprime les anciens, y compris les `AAAA` (IPv6) qui ne mènent pas à ce serveur. Vérifie depuis le **PC** :

  ```powershell
  nslookup mottelet.dev
  nslookup admin.mottelet.dev
  ```

## 1. Sécuriser le serveur (à faire en premier)

### 1.1 Mises à jour

**VPS**, avec le compte fourni par l'hébergeur (`debian` ou `root`) :

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y wireguard ufw fail2ban python3-systemd unattended-upgrades curl ca-certificates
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
sudo ufw allow OpenSSH          # provisoire : retiré à l'étape 1.7
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 51820/udp        # VPN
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

# Moins de 8 Go de mémoire : fichier d'échange
sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

> **Docker contourne ufw** : un port publié par un conteneur est ouvert à tout Internet, même si ufw le bloque. Dans
> `docker-compose.yml`, les ports commencent donc par `127.0.0.1:` et la base n'en publie aucun. Ne retire jamais ce préfixe.

Si ton hébergeur propose un pare-feu dans son interface, ouvre-y seulement 22, 80, 443 en TCP et 51820 en UDP.

### 1.6 VPN WireGuard (gratuit)

**PC** : installe l'application depuis https://www.wireguard.com/install/, puis « Ajouter un tunnel » > « Ajouter un tunnel vide ».
Elle crée une clé et affiche ta **clé publique** : copie-la. La clé privée ne quitte jamais ton PC. Laisse la fenêtre ouverte.

**VPS** : remplace la première ligne par ta clé publique, puis colle le bloc.

```bash
CLE_PC="colle_ici_la_cle_publique_du_PC"

sudo sh -c 'umask 077; wg genkey > /etc/wireguard/serveur.key; wg pubkey < /etc/wireguard/serveur.key > /etc/wireguard/serveur.pub'
sudo sh -c "umask 077; cat > /etc/wireguard/wg0.conf" <<EOF
[Interface]
Address = 10.8.0.1/24
ListenPort = 51820
PrivateKey = $(sudo cat /etc/wireguard/serveur.key)

# PC
[Peer]
PublicKey = $CLE_PC
AllowedIPs = 10.8.0.2/32
EOF
sudo systemctl enable --now wg-quick@wg0
sudo cat /etc/wireguard/serveur.pub    # clé publique du serveur, pour le PC
```

**PC** : dans la fenêtre WireGuard, nomme le tunnel `vps`, garde la ligne `PrivateKey` et complète :

```ini
[Interface]
PrivateKey = (déjà remplie)
Address = 10.8.0.2/32

[Peer]
PublicKey = cle_publique_du_serveur
Endpoint = IP_DU_VPS:51820
AllowedIPs = 10.8.0.1/32
PersistentKeepalive = 25
```

Enregistre et active. Seul le trafic vers ton serveur passe par le VPN, ta navigation habituelle n'est pas ralentie. Vérifie :

```powershell
ping 10.8.0.1
ssh raph@10.8.0.1
```

Crée un raccourci `vps` pour SSH, puis, dans un PowerShell **ouvert en administrateur**, fais passer l'administration par le VPN :

```powershell
Add-Content $env:USERPROFILE\.ssh\config "Host vps`n  HostName 10.8.0.1`n  User raph"
Add-Content $env:windir\System32\drivers\etc\hosts "`n10.8.0.1 admin.mottelet.dev"
```

### 1.7 Fermer SSH au public

Seulement si `ssh vps` fonctionne dans une **nouvelle** fenêtre, VPN activé. **VPS** :

```bash
sudo ufw allow in on wg0 to any port 22 proto tcp
sudo ufw delete allow OpenSSH
sudo ufw status
sudo reboot
```

Après le redémarrage, `ssh vps` doit marcher, et `ssh raph@IP_DU_VPS` ne plus répondre.

> **Si tu perds le VPN** (PC en panne, clé perdue) : la console KVM de l'espace client de l'hébergeur donne accès au serveur avec le mot
> de passe de `raph`. Garde-le dans un gestionnaire de mots de passe.

### 1.8 Ajouter un téléphone ou un autre appareil

Installe l'application WireGuard (App Store, Play Store ou https://www.wireguard.com/install/). **VPS** : change les trois premières
lignes, avec un numéro différent par appareil (3, 4, 5...), puis colle le bloc.

```bash
NOM="Telephone"
NUMERO=3
IP_VPS="IP_DU_VPS"

sudo apt install -y qrencode
CLE=$(wg genkey); PUB=$(echo "$CLE" | wg pubkey)
printf '\n# %s\n[Peer]\nPublicKey = %s\nAllowedIPs = 10.8.0.%s/32\n' "$NOM" "$PUB" "$NUMERO" | sudo tee -a /etc/wireguard/wg0.conf
sudo wg set wg0 peer "$PUB" allowed-ips "10.8.0.$NUMERO/32"
CONF="[Interface]
PrivateKey = $CLE
Address = 10.8.0.$NUMERO/32

[Peer]
PublicKey = $(sudo cat /etc/wireguard/serveur.pub)
Endpoint = $IP_VPS:51820
AllowedIPs = 10.8.0.1/32, $IP_VPS/32
PersistentKeepalive = 25"
echo "$CONF" | qrencode -t ansiutf8
```

Dans l'application du téléphone : « + » > « Scanner un QR code ». Pour un ordinateur, `echo "$CONF"` affiche le texte à coller dans un
tunnel vide. Efface ensuite la clé de l'écran : `unset CLE CONF; clear`.

`AllowedIPs` contient aussi l'adresse publique du serveur : `admin.mottelet.dev` passe ainsi par le VPN sans toucher au fichier
`hosts`, impossible à modifier sur un téléphone. Active le VPN, puis ouvre https://admin.mottelet.dev/admin/.

**Appareil perdu ou volé** : supprime son bloc `[Peer]` de `/etc/wireguard/wg0.conf`, puis `sudo systemctl restart wg-quick@wg0`. Son
accès est coupé, les autres appareils continuent.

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

À partir d'ici, le VPN doit être activé sur le PC.

Ce sont **les mêmes images que sur ton PC** : rien n'y est propre à un serveur, tout se règle au démarrage. Le `build` ci-dessous
réutilise ce qui est déjà construit et leur donne seulement un nom simple.

Vérifie d'abord le processeur du serveur avec `uname -m` (**VPS**). `x86_64` : rien à faire. `aarch64` : ajoute avant le `build`
`$env:DOCKER_DEFAULT_PLATFORM="linux/arm64"` (construction bien plus lente).

**PC** :

```powershell
docker compose -f deploy/docker-compose.yml build
docker save -o deploy/envoi/images.tar portfolio-db portfolio-backend portfolio-frontend
scp deploy/envoi/images.tar deploy/docker-compose.yml deploy/.env.example deploy/sauvegarde.sh nginx/mottelet.dev.conf vps:portfolio/
```

Les images ne contiennent ni `.env`, ni contenu, ni modèle d'IA : seulement le code et ses dépendances. Les modèles (environ 1,3 Go)
se téléchargeront seuls sur le serveur.

## 4. Envoyer le contenu

**PC** : la base, sans le trafic ni les connexions enregistrés en local, puis les images du site.

```powershell
docker compose up -d db
docker compose exec db sh -c 'pg_dump -U $POSTGRES_USER -d $POSTGRES_DB -Fc --no-owner --exclude-table-data=visitors_app_* --exclude-table-data=ai_agent_app_agentquestion --exclude-table-data=axes_* --exclude-table-data=django_session -f /tmp/portfolio.dump'
docker compose cp db:/tmp/portfolio.dump deploy/envoi/portfolio.dump
scp deploy/envoi/portfolio.dump vps:portfolio/
scp -r backend/media vps:portfolio/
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
- [ ] VPN **activé** : https://admin.mottelet.dev/admin/ accepte ton compte, et le tableau de bord du trafic affiche de vraies adresses IP.
- [ ] VPN **désactivé**, ou depuis un téléphone en 4G : https://admin.mottelet.dev ne répond pas.
- [ ] https://mottelet.dev/get_projects/projects/list affiche « 404 » : l'API n'est pas publique.
- [ ] Une question à l'agent obtient une réponse (`sudo docker compose logs -f backend` montre le téléchargement du modèle).
- [ ] Depuis le **PC**, `curl.exe -m 5 http://IP_DU_VPS:8000` et `:3000` échouent, comme `ssh raph@IP_DU_VPS`.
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
scp -r vps:portfolio/sauvegardes deploy/envoi/
```

Pour restaurer : `sudo docker compose stop backend`, puis les lignes `cp` et `pg_restore` de l'étape 5 avec le fichier voulu, puis `sudo docker compose up -d`.

## 9. Publier une nouvelle version

**PC** :

```powershell
docker compose -f deploy/docker-compose.yml build
docker save -o deploy/envoi/images.tar portfolio-db portfolio-backend portfolio-frontend
scp deploy/envoi/images.tar vps:portfolio/
```

**VPS** :

```bash
cd ~/portfolio && sudo sh sauvegarde.sh
sudo docker load -i images.tar && rm images.tar
sudo docker compose up -d
sudo docker image prune -f
```

La base se met à jour seule au démarrage. Pour la seule partie front, remplace les trois noms par `portfolio-frontend`.

Le contenu se modifie ensuite directement sur https://admin.mottelet.dev/admin/, VPN activé. **Ne refais pas l'étape 4** après la mise en
ligne : elle remplacerait le contenu du serveur par celui de ton PC.

`docker compose down` conserve les données ; `docker compose down -v` les **efface**.

## 10. Ce qui protège l'administration

1. **VPN** : hors de WireGuard, nginx coupe la connexion sans répondre. Un mot de passe volé ne suffit donc pas.
2. **Django** : `/admin` n'existe que sur le nom `admin.mottelet.dev` (`ADMIN_HOST`), même si nginx était mal réglé.
3. **Connexion** : 5 échecs bloquent le compte pendant 15 minutes, et une session se ferme au bout de 12 heures.
4. **Toi** : un mot de passe long et unique, gardé dans un gestionnaire.

Le nom `admin.mottelet.dev` n'est pas secret et n'a pas à l'être : les certificats HTTPS sont publiés dans des registres ouverts. C'est
le VPN qui protège, pas un nom difficile à deviner. `mottelet.admin.dev` est impossible : ce serait un sous-domaine d'`admin.dev`,
qui ne t'appartient pas.
