# Mise en ligne de mottelet.dev sur un VPS Debian 13

Procédure complète, dans l'ordre, avec les erreurs rencontrées et leur solution.

## Conventions

| Repère | Où taper la commande |
|---|---|
| **[VPS]** | Terminal du serveur : `ssh debian@IP_DU_VPS`, puis le mot de passe |
| **[PC]** | PowerShell sur Windows |
| **[OVH]** | Espace client OVH, dans le navigateur |
| **[Téléphone]** | Application WireGuard |

- `IP_DU_VPS` : l'IPv4 du serveur (étape 1). Remplace-la partout.
- Les lignes après `#` sont des commentaires : ce que la commande doit afficher.
- Les commandes Docker se lancent **toujours avec `sudo`**, depuis `~/professional-portfolio/deploy`.

## Architecture

```text
Internet ──443──> nginx ──> mottelet.dev        ──> frontend (127.0.0.1:3000) ──> backend ──> db
VPN      ──443──> nginx ──> admin.mottelet.dev  ──> backend  (127.0.0.1:8000)
VPN      ──22───> SSH
```

- Les conteneurs n'écoutent que sur `127.0.0.1` : rien n'est joignable directement depuis Internet.
- nginx est la seule entrée publique (ports 80 et 443).
- L'administration Django et SSH ne répondent qu'à travers le VPN WireGuard.

---

## 1. Informations du serveur

**[VPS]**

```bash
cat /etc/debian_version
# 13.x

uname -m
# x86_64

free -h
# Mem: total ≥ 4 Gi conseillé (sinon, voir LLM_MODEL à l'étape 9.3)

curl -4 -s ifconfig.me; echo
# 51.xx.xx.xx   ← c'est IP_DU_VPS, note-la
```

---

## 2. DNS chez OVH

### 2.1 Neutraliser l'hébergement web gratuit

OVH fournit un hébergement gratuit (« Start 10M ») avec le domaine. Il rattache `mottelet.dev` et `www` à son propre serveur, qui répond à la place du VPS. C'est ce qui fait échouer Certbot (étape 11).

**[OVH]** Web Cloud > Hébergements > ton hébergement > onglet **Multisite**.

- Le diagnostic propose d'ajouter un AAAA `2001:41d0:301::29` : **ne l'ajoute pas**.
- « can't delete domain of start hosting » : OVH refuse de détacher le domaine. Ce n'est pas bloquant : l'étape 2.2 suffit, puisque l'hébergement n'est utilisé que si le DNS pointe vers lui.
- Facultatif : résilie l'hébergement (ton nom en haut à droite > Gestion des services > hébergement > « … » > Résilier), s'il ne contient ni site ni e-mail utiles.

### 2.2 Zone DNS

**[OVH]** Web Cloud > Noms de domaine > `mottelet.dev` > **Zone DNS**.

**Supprimer**, pour la racine (`@`), `www` et `admin` :

- tous les enregistrements **AAAA** (adresses `2001:41d0:…`) ;
- tout **A** dont la cible n'est pas `IP_DU_VPS` (par exemple `213.186.33.x`, l'hébergement OVH) ;
- tout **CNAME** sur `www` ;
- toute entrée de l'onglet **Redirection** sur ces noms.

**Garder** : `NS`, `MX`, `TXT` (dont `ownercheck`), `SPF`.

**Créer ou corriger** : « Ajouter une entrée » > **Mode simple**, une fois par ligne.

| Type | Sous-domaine | Cible | TTL |
|---|---|---|---|
| A | *(vide)* ou `@` | `IP_DU_VPS` | Par défaut |
| A | `www` | `IP_DU_VPS` | Par défaut |
| A | `admin` | `IP_DU_VPS` | Par défaut |

> - Type **A**, jamais **HTTPS** : ce type existe dans la liste, mais il ne sert pas ici.
> - Sous-domaine : `admin`, pas `admin.mottelet.dev`. Sinon, l'aperçu affiche `admin.mottelet.dev.mottelet.dev.`
> - **Jamais d'AAAA pour `admin`** : le VPN passe en IPv4, et un navigateur qui passerait par l'IPv6 serait refusé.

Résultat attendu dans la zone :

```text
@         NS    dns17.ovh.net.
@         A     IP_DU_VPS
www       A     IP_DU_VPS
admin     A     IP_DU_VPS
ownercheck TXT  "…"
```

### 2.3 Vérifier la propagation

Il faut compter jusqu'à une heure. Tu peux continuer les étapes 3 à 10 en attendant.

**[VPS]**

```bash
sudo apt install -y dnsutils

for n in mottelet.dev www.mottelet.dev admin.mottelet.dev; do
  echo "== $n"
  echo -n "A    : "; dig +short A $n @1.1.1.1 | tr '\n' ' '; echo
  echo -n "AAAA : "; dig +short AAAA $n @1.1.1.1 | tr '\n' ' '; echo
  echo -n "OVH  : "; dig +short A $n @dns17.ovh.net | tr '\n' ' '; echo
done
# == mottelet.dev
# A    : IP_DU_VPS
# AAAA :                 ← doit être vide
# OVH  : IP_DU_VPS
# (idem pour www et admin)
```

- La ligne `OVH` interroge directement le serveur DNS d'OVH : c'est la valeur à jour.
- La ligne `A` passe par un résolveur public, qui peut garder l'ancienne valeur pendant la durée du TTL.

---

## 3. Mises à jour et outils

**[VPS]**

```bash
cd ~
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y wireguard ufw fail2ban python3-systemd unattended-upgrades \
  curl ca-certificates nginx certbot qrencode git dnsutils
sudo reboot
# La connexion se ferme. Attendre une minute.
```

**[PC]**

```powershell
ssh debian@IP_DU_VPS
# debian@IP_DU_VPS's password:   ← ton mot de passe
```

---

## 4. Sécuriser SSH (connexion par mot de passe)

**[VPS]**

```bash
sudo passwd debian
# New password: / Retype new password:
# passwd: password updated successfully
```

> Mot de passe long et unique, à garder dans un gestionnaire. Il sert aussi pour la console KVM d'OVH si le VPN tombe.

```bash
sudo tee /etc/ssh/sshd_config.d/00-securite.conf <<'EOF'
PermitRootLogin no
PasswordAuthentication yes
AllowUsers debian
MaxAuthTries 3
LoginGraceTime 30
X11Forwarding no
EOF

sudo sshd -t && sudo systemctl reload ssh
# (aucune sortie = OK)
```

> Garde cette fenêtre ouverte. Dans une **nouvelle** fenêtre **[PC]**, vérifie que `ssh debian@IP_DU_VPS` fonctionne toujours.

---

## 5. Pare-feu, fail2ban, mises à jour automatiques, swap

**[VPS]**

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH          # provisoire, retiré à l'étape 7
sudo ufw allow 80/tcp           # Certbot + redirection HTTPS
sudo ufw allow 443/tcp          # site
sudo ufw allow 51820/udp        # VPN
sudo ufw enable
# Command may disrupt existing ssh connections. Proceed with operation (y|n)? y
# Firewall is active and enabled on system startup

sudo ufw status
# Status: active
# OpenSSH      ALLOW  Anywhere
# 80/tcp       ALLOW  Anywhere
# 443/tcp      ALLOW  Anywhere
# 51820/udp    ALLOW  Anywhere
# (+ les mêmes lignes en (v6))
```

```bash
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
sudo fail2ban-client status sshd
# Status for the jail: sshd
# |- Filter ...
# `- Actions ... Currently banned: 0
```

```bash
sudo dpkg-reconfigure -plow unattended-upgrades
# Répondre « Oui »
```

```bash
sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
free -h
# Swap:  4.0Gi
```

> **[OVH]** Si le pare-feu réseau d'OVH (« Network Firewall ») est actif sur l'IP, ouvre-y seulement 22, 80 et 443 en TCP, et 51820 en UDP.

---

## 6. VPN WireGuard

Chaque appareil a deux clés :

- une **clé privée**, qui ne quitte jamais l'appareil ;
- une **clé publique**, que tu donnes à l'autre côté.

Le serveur doit connaître la clé publique du PC, et le PC celle du serveur.

> `/etc/wireguard` n'est lisible que par root. Sans `sudo`, `ls` n'affiche rien et `cd /etc/wireguard` échoue sans prévenir. Toutes les commandes ci-dessous utilisent donc des **chemins complets** avec `sudo`.

### 6.1 Clés du serveur

**[VPS]**

```bash
which wg
# /usr/bin/wg        (sinon : sudo apt install -y wireguard)

sudo install -d -m 700 /etc/wireguard
sudo sh -c 'umask 077; wg genkey > /etc/wireguard/serveur.key; wg pubkey < /etc/wireguard/serveur.key > /etc/wireguard/serveur.pub'

sudo ls -l /etc/wireguard
# -rw------- 1 root root 45 ... serveur.key
# -rw------- 1 root root 45 ... serveur.pub

sudo cat /etc/wireguard/serveur.pub
# AbCd...=      ← CLÉ PUBLIQUE DU SERVEUR : à copier pour le PC (6.4)
```

> N'affiche jamais `serveur.key`.

### 6.2 Clés du PC

**[PC]**

1. Installe WireGuard pour Windows depuis https://www.wireguard.com/install/.
2. Clique sur la flèche à côté de « Ajouter un tunnel », puis sur **« Ajouter un tunnel vide… »**.
3. La fenêtre a déjà créé les clés du PC :
    - en haut, **« Clé publique : … »** : c'est la clé publique du PC, **copie-la** ;
    - la ligne `PrivateKey = …` est la clé privée : ne la modifie pas.
4. Laisse la fenêtre ouverte.

### 6.3 Configuration du serveur

**[VPS]** Remplace la valeur de `CLE_PC` par la clé publique du PC, puis colle le bloc entier.

```bash
CLE_PC="colle_ici_la_cle_publique_du_PC"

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

sudo ls -l /etc/wireguard
# serveur.key  serveur.pub  wg0.conf

sudo wg show
# interface: wg0
#   public key: AbCd...=
#   listening port: 51820
# peer: (clé du PC)
#   allowed ips: 10.8.0.2/32
```

### 6.4 Configuration du PC

**[PC]** Dans la fenêtre restée ouverte :

1. **Nom** : `vps`.
2. Garde `PrivateKey`, puis complète le texte pour obtenir exactement ceci :

```ini
[Interface]
PrivateKey = (déjà remplie, ne pas modifier)
Address = 10.8.0.2/32

[Peer]
PublicKey = CLE_PUBLIQUE_DU_SERVEUR
Endpoint = IP_DU_VPS:51820
AllowedIPs = 10.8.0.1/32, IP_DU_VPS/32
PersistentKeepalive = 25
```

3. Clique sur **Enregistrer**, puis sur **Activer**.

| Ligne | Rôle |
|---|---|
| `Endpoint = IP_DU_VPS:51820` | Adresse **où le PC ouvre le tunnel**. `51820` est le port d'écoute de WireGuard (`ListenPort`, ouvert dans ufw). |
| `AllowedIPs = 10.8.0.1/32, IP_DU_VPS/32` | Destinations **envoyées dans le tunnel** : l'adresse du serveur dans le VPN, puis son adresse publique. SSH et `admin.mottelet.dev` passent ainsi par le VPN, et nginx voit `10.8.0.2`. |
| `/32` | Cette adresse seule, pas une plage. |

Exemple avec `IP_DU_VPS = 51.75.12.34` :

```ini
Endpoint = 51.75.12.34:51820
AllowedIPs = 10.8.0.1/32, 51.75.12.34/32
```

Le reste de la navigation ne passe pas par le VPN.

### 6.5 Tester

**[PC]**, VPN activé :

```powershell
ping 10.8.0.1
# Reply from 10.8.0.1: bytes=32 time=..ms TTL=64   (x4)
# Packets: Sent = 4, Received = 4, Lost = 0

ssh debian@IP_DU_VPS
# demande le mot de passe, puis connexion (désormais via le VPN)
```

**[VPS]**

```bash
sudo wg show
# latest handshake: X seconds ago
# transfer: ... received, ... sent
```

---

## 7. Fermer SSH au public

> Seulement si l'étape 6.5 a réussi.

**[VPS]**

```bash
sudo ufw allow in on wg0 to any port 22 proto tcp
sudo ufw delete allow OpenSSH
sudo ufw status
# 22/tcp on wg0   ALLOW  Anywhere
# 80/tcp, 443/tcp, 51820/udp   ALLOW  Anywhere
# (plus de ligne OpenSSH)
sudo reboot
```

**[PC]**, une minute plus tard :

```powershell
ssh debian@IP_DU_VPS
# VPN activé    : connexion OK
# VPN désactivé : aucune réponse (Ctrl+C)
```

> **VPN perdu** : console KVM (espace client OVH > VPS > KVM), avec le mot de passe de `debian`.

---

## 8. Docker

**[VPS]**

```bash
cd ~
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
sudo systemctl enable docker

sudo docker run --rm hello-world
# Hello from Docker!
```

> `docker ps` sans `sudo` affiche `permission denied … docker.sock` : c'est normal. On n'ajoute pas `debian` au groupe `docker`, qui équivaut à root.

---

## 9. Récupérer le code

### 9.1 Pousser la dernière version

**[PC]**

```powershell
cd C:\Users\Raph\Desktop\professional-portfolio
git status
# vérifier qu'aucun .env ni db.sqlite3 n'apparaît
git add -A
git commit -m "Version à déployer"
git push origin refonte-nextjs
```

### 9.2 Cloner sur le serveur

**[VPS]** Si le dépôt est privé, Git demande :

- **Username** : `raphael-mottelet`
- **Password** : un jeton GitHub (Settings > Developer settings > Fine-grained tokens, limité à ce dépôt, droit *Contents: Read*)

```bash
cd ~
git clone -b refonte-nextjs https://github.com/raphael-mottelet/professional-portfolio.git
# Cloning into 'professional-portfolio'... done.

cd ~/professional-portfolio/deploy
mkdir -p media translation_models llm_models geoip
ls
# DEPLOIEMENT.md  docker-compose.yml  envoi  geoip  llm_models  media  sauvegarde.sh  translation_models
```

> À partir d'ici, **le dossier du projet est `~/professional-portfolio/deploy`**.

### 9.3 Fichier `.env`

**[VPS]** Les secrets sont générés automatiquement. Ce fichier est ignoré par Git (`deploy/.gitignore`).

```bash
cd ~/professional-portfolio/deploy
umask 077
cat > .env <<EOF
POSTGRES_USER=portfolio
POSTGRES_PASSWORD=$(openssl rand -hex 24)
POSTGRES_DB=portfolio

DJANGO_SUPERUSER_USERNAME=
DJANGO_SUPERUSER_EMAIL=
DJANGO_SUPERUSER_PASSWORD=

DJANGO_SECRET_KEY=$(openssl rand -hex 50)
DJANGO_DEBUG=False
DJANGO_HTTPS=True
DJANGO_ALLOWED_HOSTS=admin.mottelet.dev,backend,localhost
ADMIN_HOST=admin.mottelet.dev
CORS_ORIGINS=https://mottelet.dev
CSRF_TRUSTED_ORIGINS=https://admin.mottelet.dev
FRONTEND_URL=https://mottelet.dev
TRUSTED_PROXIES=1

# Moins de 4 Go de mémoire : retirer le « # » pour se passer du modèle d'IA
# LLM_MODEL=
EOF
umask 022

ls -l .env
# -rw------- 1 debian debian ... .env
```

---

## 10. Construire et démarrer les conteneurs

### 10.1 Construire

**[VPS]**

```bash
cd ~/professional-portfolio/deploy
sudo docker compose build
# ✔ Image portfolio-backend  Built
# ✔ Image portfolio-frontend Built
# ✔ Image portfolio-db       Built

sudo docker images | grep portfolio
# portfolio-backend:latest ...
# portfolio-db:latest ...
# portfolio-frontend:latest ...
```

### 10.2 Démarrer

```bash
cd ~/professional-portfolio/deploy
sudo chown -R 1000:1000 media translation_models llm_models geoip
sudo docker compose up -d
# ✔ Container portfolio-db-1        Healthy
# ✔ Container portfolio-backend-1   Healthy
# ✔ Container portfolio-frontend-1  Started
```

> - `build` construit seulement : un `docker compose ps` vide juste après est normal. Il faut lancer `up -d`.
> - Sans `-d`, les conteneurs s'arrêtent dès que tu fais Ctrl+C ou que tu fermes le terminal.

```bash
sudo docker compose ps
# NAME                   STATUS
# portfolio-db-1         Up ... (healthy)
# portfolio-backend-1    Up ... (healthy)
# portfolio-frontend-1   Up ... (healthy)
# (relancer toutes les 30 s jusqu'à 3 × healthy, 1 à 3 minutes)

sudo docker compose logs -f backend
# migrations, puis téléchargement des modèles (~1,3 Go)
# et de la base de géolocalisation (« Base de géolocalisation installée »)
# Ctrl+C pour quitter : les conteneurs continuent
```

### 10.3 Tester sur le serveur, avant de l'exposer

```bash
curl -s http://localhost:8000/health/; echo
# {"status": "ok"}

curl -s -A "Mozilla/5.0" -o /dev/null -w "%{http_code}\n" http://127.0.0.1:3000/
# 200
```

| Résultat | Cause | Normal ? |
|---|---|---|
| `Bad Request (400)` sur `http://127.0.0.1:8000/…` | Django n'accepte que les noms de `DJANGO_ALLOWED_HOSTS` ; `127.0.0.1` n'en fait pas partie. Utilise `localhost`. | Oui |
| `403` sur le port 3000 sans `-A` | L'anti-robots du site bloque `curl`. Ajoute `-A "Mozilla/5.0"`. | Oui |

### 10.4 Créer le compte admin

```bash
cd ~/professional-portfolio/deploy
sudo docker compose exec backend python manage.py createsuperuser
# Username: raph
# Email address: ...
# Password: / Password (again):     ← rien ne s'affiche pendant la frappe
# Superuser created successfully.
```

### 10.5 Commandes utiles

Toujours depuis `~/professional-portfolio/deploy` :

| Action | Commande |
|---|---|
| État | `sudo docker compose ps` |
| Journaux | `sudo docker compose logs -f backend` (ou `frontend`, `db`) |
| 50 dernières lignes | `sudo docker compose logs --tail 50 backend` |
| Redémarrer | `sudo docker compose restart` |
| Arrêter (garde les données) | `sudo docker compose down` |
| **Tout effacer, base comprise** | `sudo docker compose down -v` |

Les conteneurs redémarrent seuls après un `reboot` (`restart: unless-stopped`).

---

## 11. (Facultatif) Importer la base du PC

> Uniquement avant de saisir du contenu sur le serveur : l'import **remplace** la base du serveur.

**[PC]**, VPN activé :

```powershell
cd C:\Users\Raph\Desktop\professional-portfolio
docker compose up -d db
docker compose exec db sh -c 'pg_dump -U $POSTGRES_USER -d $POSTGRES_DB -Fc --no-owner --exclude-table-data=visitors_app_* --exclude-table-data=ai_agent_app_agentquestion --exclude-table-data=axes_* --exclude-table-data=django_session -f /tmp/portfolio.dump'
docker compose cp db:/tmp/portfolio.dump .\portfolio.dump
scp .\portfolio.dump debian@IP_DU_VPS:professional-portfolio/deploy/
scp -r .\backend\media debian@IP_DU_VPS:professional-portfolio/deploy/
```

**[VPS]**

```bash
cd ~/professional-portfolio/deploy
sudo docker compose stop backend frontend
sudo docker compose cp portfolio.dump db:/tmp/portfolio.dump
sudo docker compose exec db sh -c 'pg_restore -U $POSTGRES_USER -d $POSTGRES_DB --no-owner --clean --if-exists /tmp/portfolio.dump'
# quelques avertissements « does not exist » : normal
rm portfolio.dump
sudo chown -R 1000:1000 media
sudo docker compose up -d
sudo docker compose exec backend python manage.py changepassword TON_IDENTIFIANT
# le compte arrive avec son mot de passe du PC : le changer
```

---

## 12. Certificat HTTPS (Certbot)

### 12.1 Prérequis

L'étape 2.3 doit être validée : chaque nom renvoie seulement `IP_DU_VPS`, sans AAAA.

**[VPS]**

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://mottelet.dev
# 200   (page par défaut de nginx, servie depuis /var/www/html)
```

### 12.2 Essai à blanc

Il ne compte pas dans la limite de 5 échecs par heure de Let's Encrypt.

```bash
cd ~
sudo certbot certonly --webroot -w /var/www/html \
  -d mottelet.dev -d www.mottelet.dev -d admin.mottelet.dev --dry-run
# Enter email address: ton@email     (premier lancement)
# (Y)es/(N)o: Y                       (conditions)
# (Y)es/(N)o: N                       (partage de l'e-mail)
# The dry run was successful.
```

> Tape `-d www.mottelet.dev` **en texte simple**. Un copier-coller depuis une page web peut le transformer en lien `[www.mottelet.dev](https://…)`.

### 12.3 Certificat réel

```bash
sudo certbot certonly --webroot -w /var/www/html \
  -d mottelet.dev -d www.mottelet.dev -d admin.mottelet.dev \
  --deploy-hook "systemctl reload nginx"
# Successfully received certificate.
# Certificate is saved at: /etc/letsencrypt/live/mottelet.dev/fullchain.pem
# Key is saved at:         /etc/letsencrypt/live/mottelet.dev/privkey.pem
# This certificate expires on AAAA-MM-JJ.
# Certbot has set up a scheduled task to automatically renew this certificate

sudo ls /etc/letsencrypt/live/mottelet.dev/
# README  cert.pem  chain.pem  fullchain.pem  privkey.pem

systemctl list-timers | grep certbot
# ... certbot.timer   certbot.service
```

### 12.4 Erreurs Certbot

| Message | Cause | Solution |
|---|---|---|
| `unauthorized` : *The key authorization file from the server did not match this challenge*, la fin de la clé reçue (`got …`) étant différente de celle attendue | Un autre serveur répond, en général l'hébergement gratuit OVH. Le nom en échec (ici `mottelet.dev` et `www`) pointe encore vers lui, souvent par un AAAA ou un ancien A. | Étapes 2.1 à 2.3, attendre la propagation, puis `--dry-run` |
| `unauthorized` ou `404` | Un A ou un AAAA pointe ailleurs | Étape 2.2 |
| `timeout` / `connection refused` | Port 80 fermé | `sudo ufw allow 80/tcp`, pare-feu OVH |
| `too many failed authorizations` | Limite d'essais atteinte | Attendre une heure, n'utiliser que `--dry-run` en attendant |

---

## 13. Exposer le site avec nginx

### 13.1 Installer la configuration

**[VPS]** La configuration est dans le dépôt cloné.

```bash
sudo cp ~/professional-portfolio/nginx/mottelet.dev.conf /etc/nginx/sites-available/mottelet.dev
sudo ln -s /etc/nginx/sites-available/mottelet.dev /etc/nginx/sites-enabled/mottelet.dev
sudo rm /etc/nginx/sites-enabled/default

# Debian 13 : nginx.conf contient déjà « server_tokens off; », et un doublon bloque nginx
grep -n "server_tokens" /etc/nginx/nginx.conf
# NN:	server_tokens off;
sudo sed -i '/^server_tokens off;/d' /etc/nginx/sites-available/mottelet.dev

sudo nginx -t
# nginx: the configuration file /etc/nginx/nginx.conf syntax is ok
# nginx: configuration file /etc/nginx/nginx.conf test is successful

sudo systemctl reload nginx
sudo systemctl enable nginx

sudo certbot renew --dry-run
# Congratulations, all simulated renewals succeeded
```

### 13.2 Erreurs nginx

| Message | Solution |
|---|---|
| `"server_tokens" directive is duplicate in /etc/nginx/sites-enabled/mottelet.dev:23` | La commande `sed` ci-dessus, puis `sudo nginx -t` |
| `Address family not supported` | Serveur sans IPv6 : `sudo nano /etc/nginx/sites-available/mottelet.dev`, supprimer les lignes `listen [::]…`, puis `sudo nginx -t` |
| `Job for nginx.service failed` après `reload` | La config est refusée et nginx tourne toujours avec l'ancienne. Lire `sudo nginx -t` et corriger. |
| `ln: … File exists` | Le lien existe déjà : ignorer |

### 13.3 Comportement attendu

| Adresse | Résultat |
|---|---|
| `https://mottelet.dev` | Le site (frontend, `127.0.0.1:3000`) |
| `https://www.mottelet.dev` | Redirection vers `https://mottelet.dev` |
| `https://admin.mottelet.dev` | Administration Django (`127.0.0.1:8000`), **VPN seulement** ; hors VPN, connexion coupée sans réponse |
| `http://…` | Redirection vers HTTPS |
| IP directe ou nom inconnu | Aucune réponse |

---

## 14. Vérifications finales

- [ ] `https://mottelet.dev` affiche le site, et `https://www.mottelet.dev` y redirige.
- [ ] `https://mottelet.dev/get_projects/projects/list` affiche **404** : l'API n'est pas publique.
- [ ] VPN **activé** : `https://admin.mottelet.dev/admin/` affiche la connexion et accepte le compte de l'étape 10.4.
- [ ] VPN **désactivé** : `https://admin.mottelet.dev` ne répond pas. Un message « upstream connect error » ou « connexion réinitialisée » est normal.
- [ ] VPN **désactivé** : `ssh debian@IP_DU_VPS` ne répond pas.
- [ ] Les ports des conteneurs ne sont pas joignables de l'extérieur (commande ci-dessous).
- [ ] Après `sudo reboot`, le site revient seul (commande ci-dessous).
- [ ] Le contenu saisi dans l'admin apparaît sur le site, et l'agent répond.

**[PC]**, VPN désactivé :

```powershell
curl.exe -m 5 http://IP_DU_VPS:3000
curl.exe -m 5 http://IP_DU_VPS:8000
# échec (timeout) pour les deux
```

**[VPS]**, après `sudo reboot` :

```bash
cd ~/professional-portfolio/deploy && sudo docker compose ps
# 3 × (healthy)
```

> Une section vide dans l'admin reste vide sur le site. Sans présentation, le haut de la page n'est qu'un aplat de couleur.

---

## 15. Sauvegardes

### 15.1 Automatiques

Chaque nuit à 4 h, gardées 14 jours.

**[VPS]**

```bash
cd ~/professional-portfolio/deploy
sudo sh sauvegarde.sh && ls -lh sauvegardes
# base-AAAA-MM-JJ.dump
# media-AAAA-MM-JJ.tar.gz

echo "0 4 * * * root sh /home/debian/professional-portfolio/deploy/sauvegarde.sh" | sudo tee /etc/cron.d/portfolio
```

### 15.2 Copie sur le PC

À faire régulièrement : une sauvegarde qui ne reste que sur le serveur disparaît avec lui.

**[PC]**, VPN activé :

```powershell
scp -r debian@IP_DU_VPS:professional-portfolio/deploy/sauvegardes .
```

### 15.3 Restaurer

**[VPS]**

```bash
cd ~/professional-portfolio/deploy
sudo docker compose stop backend frontend
sudo docker compose cp sauvegardes/base-AAAA-MM-JJ.dump db:/tmp/base.dump
sudo docker compose exec db sh -c 'pg_restore -U $POSTGRES_USER -d $POSTGRES_DB --no-owner --clean --if-exists /tmp/base.dump'
sudo tar -xzf sauvegardes/media-AAAA-MM-JJ.tar.gz     # restaure aussi les images
sudo chown -R 1000:1000 media
sudo docker compose up -d
```

---

## 16. Ajouter un téléphone au VPN

### 16.1 Application

- **iPhone** : « WireGuard » sur l'App Store
- **Android** : « WireGuard » sur le Play Store

### 16.2 Créer le profil

Les clés du téléphone sont créées sur le serveur, puis transmises par un QR code.

**[VPS]** Change `NUMERO` (3 pour le premier téléphone, puis 4, 5… ; le PC a le 2) et `IP_VPS`.

```bash
NOM="Telephone"
NUMERO=3
IP_VPS="IP_DU_VPS"

CLE=$(wg genkey)
PUB=$(echo "$CLE" | wg pubkey)

printf '\n# %s\n[Peer]\nPublicKey = %s\nAllowedIPs = 10.8.0.%s/32\n' "$NOM" "$PUB" "$NUMERO" | sudo tee -a /etc/wireguard/wg0.conf
# # Telephone
# [Peer]
# PublicKey = ...
# AllowedIPs = 10.8.0.3/32

sudo wg set wg0 peer "$PUB" allowed-ips "10.8.0.$NUMERO/32"

printf '[Interface]\nPrivateKey = %s\nAddress = 10.8.0.%s/32\n\n[Peer]\nPublicKey = %s\nEndpoint = %s:51820\nAllowedIPs = 10.8.0.1/32, %s/32\nPersistentKeepalive = 25\n' \
  "$CLE" "$NUMERO" "$(sudo cat /etc/wireguard/serveur.pub)" "$IP_VPS" "$IP_VPS" | qrencode -t ansiutf8
# un QR code s'affiche (agrandir la fenêtre s'il est coupé)
```

### 16.3 Scanner

**[Téléphone]**

1. WireGuard > **+** > **Scanner un QR code**, et autoriser l'appareil photo.
2. Nom du tunnel : `vps`.
3. Accepter l'ajout de la configuration VPN.

**[VPS]** Effacer la clé de l'écran :

```bash
unset CLE PUB
clear
```

### 16.4 Tester

**[Téléphone]**

1. Coupe le Wi-Fi (4G ou 5G) et active le tunnel `vps`.
2. Ouvre `https://admin.mottelet.dev/admin/` : la page de connexion doit s'afficher.
3. Désactive le tunnel : la page ne doit plus répondre.

**[VPS]**

```bash
sudo wg show
# peer: ...
#   allowed ips: 10.8.0.3/32
#   latest handshake: X seconds ago
```

### 16.5 Autre ordinateur

Même procédure que 16.2, avec un autre `NUMERO`. Remplace `| qrencode -t ansiutf8` par rien : le texte de la configuration s'affiche. Colle-le dans « Ajouter un tunnel vide » de l'application WireGuard de cet ordinateur.

### 16.6 Appareil perdu ou volé

**[VPS]**

```bash
sudo nano /etc/wireguard/wg0.conf
# supprimer les 4 lignes du bloc de l'appareil, de « # Telephone » à « AllowedIPs = 10.8.0.3/32 »
# Ctrl+O, Entrée, Ctrl+X

sudo systemctl restart wg-quick@wg0
sudo wg show
# l'appareil n'apparaît plus
```

---

## 17. Publier une nouvelle version

**[PC]**

```powershell
git push origin refonte-nextjs
```

**[VPS]**

```bash
cd ~/professional-portfolio && git pull
# Updating ... Fast-forward

cd deploy
sudo sh sauvegarde.sh
sudo docker compose up -d --build
sudo docker compose ps
# 3 × (healthy)
sudo docker image prune -f
```

- La base se met à jour seule au démarrage (migrations).
- La base de géolocalisation se télécharge au démarrage du backend si elle est absente ou a plus d'un mois.

Serveur installé avant l'ajout de la carte des visiteurs : crée une fois son dossier, avant `up -d --build`.

```bash
cd ~/professional-portfolio/deploy
mkdir -p geoip && sudo chown 1000:1000 geoip
```
- `git pull` ne touche ni `.env`, ni `media/`, ni la base.
- Si `nginx/mottelet.dev.conf` a changé : refais l'étape 13.1.

> Après la mise en ligne, ne refais pas l'étape 11 : elle remplacerait le contenu du serveur par celui du PC.

---

## 18. Variante : images construites sur le PC

À utiliser à la place des étapes 9.2 et 10.1, si tu ne veux pas construire sur le serveur. Les fichiers `deploy/` (dont `.env` et `sauvegarde.sh`) sont toujours nécessaires : clone le dépôt quand même, sans lancer `build`.

**[PC]**, VPN activé :

```powershell
cd C:\Users\Raph\Desktop\professional-portfolio
docker compose -f deploy/docker-compose.yml build
docker save -o $env:USERPROFILE\portfolio-images.tar portfolio-db portfolio-backend portfolio-frontend
scp $env:USERPROFILE\portfolio-images.tar debian@IP_DU_VPS:
```

**[VPS]**

```bash
cd ~/professional-portfolio/deploy
sudo docker load -i ~/portfolio-images.tar && rm ~/portfolio-images.tar
# Loaded image: portfolio-db:latest
# Loaded image: portfolio-backend:latest
# Loaded image: portfolio-frontend:latest
sudo chown -R 1000:1000 media translation_models llm_models geoip
sudo docker compose up -d --no-build
```

---

## 19. Dépannage

| Symptôme | Cause | Commande ou solution |
|---|---|---|
| `getent hosts` renvoie une IPv6 | AAAA restant (hébergement OVH) | Supprimer les AAAA (2.2) |
| Certbot `key authorization … did not match` | Hébergement gratuit OVH | 2.1 à 2.3 |
| `ls /etc/wireguard` vide | Dossier lisible seulement par root | `sudo ls -l /etc/wireguard` |
| Clés WireGuard absentes après 6.1 | `cd /etc/wireguard` refusé, clés créées dans `~` | Refaire 6.1 avec chemins complets, `sudo rm -f ~/serveur.*` |
| `permission denied … docker.sock` | `docker` sans `sudo` | `sudo docker …` |
| `docker compose ps` vide | Seul `build` a été lancé | `sudo docker compose up -d` |
| Conteneurs arrêtés à la fermeture du terminal | `up` sans `-d` | `sudo docker compose up -d` |
| `Bad Request (400)` sur le port 8000 | Nom non autorisé (`127.0.0.1`) | `curl http://localhost:8000/health/` |
| `403` sur le port 3000 | Anti-robots | `curl -A "Mozilla/5.0" …` |
| Conteneur `unhealthy` ou `Restarting` | Erreur au démarrage | `sudo docker compose logs --tail 50 backend` |
| `"server_tokens" directive is duplicate` | Déjà dans `nginx.conf` (Debian 13) | `sudo sed -i '/^server_tokens off;/d' /etc/nginx/sites-available/mottelet.dev` |
| Page « Welcome to nginx » | Site non activé | 13.1, `ls /etc/nginx/sites-enabled` |
| **502 Bad Gateway** | Conteneurs arrêtés ou pas encore healthy | `sudo docker compose ps`, puis `logs backend` |
| Admin injoignable, VPN activé | Tunnel inactif, ou `AllowedIPs` sans `IP_DU_VPS/32` | `sudo wg show`, 6.4 |
| Admin joignable sans VPN | AAAA sur `admin`, ou config nginx absente | Supprimer l'AAAA, 13.1 |
| Agent lent, backend qui redémarre | Mémoire insuffisante | `free -h` ; dans `.env`, `LLM_MODEL=` sans `#`, puis `sudo docker compose up -d` |
| Plus d'accès SSH | VPN coupé | Console KVM OVH, mot de passe de `debian` |

> `sudo docker compose down` garde les données. `sudo docker compose down -v` **efface la base**.
