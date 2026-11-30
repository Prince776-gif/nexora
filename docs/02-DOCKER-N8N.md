# Phases 2-3 — Docker Desktop puis n8n

## Phase 2 : Docker Desktop

### Installation

1. Télécharger : **https://www.docker.com/products/docker-desktop/** (choisir la version Windows AMD64).
2. Lancer l'installeur, cocher **« Use WSL 2 instead of Hyper-V »**.
3. Après installation, ouvrir **Docker Desktop** → ⚙ **Settings** → **Resources** → **WSL Integration** → activer **Ubuntu** → **Apply & Restart**.

### Vérification (PowerShell normal)

```powershell
docker --version
docker compose version
docker run hello-world
```

Résultat attendu : versions affichées, et « Hello from Docker! » pour le dernier.

### Dépannage

| Erreur | Solution |
|---|---|
| « Docker Desktop requires WSL 2 » | Terminer la Phase 1 (`wsl --list --verbose` = VERSION 2) |
| `docker run` reste bloqué | Vérifier que Docker Desktop est lancé (baleine dans la barre des tâches) |
| Erreur 0x80370102 | Virtualisation BIOS + `wsl --update` |

## Phase 3 : n8n

Terminal : **Ubuntu** (menu Démarrer → Ubuntu).

```bash
mkdir -p ~/nexora && cd ~/nexora
cp /mnt/c/path/to/nexora/.env.example .env
```

> `/mnt/c/...` : depuis WSL, vos fichiers Windows sont sous `/mnt/c/`. Copiez le dépôt nexora où vous voulez, par exemple `git clone <url> ~/nexora-app`.

Générer la clé de chiffrement n8n et compléter `.env` :

```bash
openssl rand -hex 24
nano .env
```

Démarrer :

```bash
docker compose up -d
docker compose ps
docker compose logs -f n8n
```

### Vérification

1. Ouvrir **http://localhost:5678** → création du compte administrateur (email + mot de passe locaux, stockés dans le volume `n8n_data`).
2. Créer un workflow test (nœud Manual Trigger → nœud Set), l'exécuter : succès attendu.
3. Persistance : `docker compose down && docker compose up -d` → le compte et le workflow sont toujours là.

### Dépannage

| Erreur | Solution |
|---|---|
| Port 5678 occupé | `docker compose down` ou changer le port dans `docker-compose.yml` (`"5679:5678"`) |
| `.env` non lu | Le fichier doit être à côté de `docker-compose.yml`, nommé exactement `.env` |
| Webhooks inaccessibles | Vérifier `WEBHOOK_URL=http://localhost:5678/` dans le compose |
