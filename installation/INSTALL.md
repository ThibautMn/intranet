# Installation en production

## Prérequis

- Python 3.11+ avec `python3-venv`
- Node.js 20+ et npm
- PostgreSQL (sur ce serveur ou joignable)
- nginx

## Étapes

1. Cloner le dépôt à l'emplacement définitif (par exemple `/opt/intranet`), avec l'utilisateur système qui fera tourner le service.

2. Créer le fichier de configuration et le remplir :

   ```bash
   cp installation/config_installation.yaml.sample installation/config_installation.yaml
   ```

   Ce fichier contient les mots de passe, clés, noms de serveur et proxy. Il est ignoré par git. C'est la seule source de configuration : le back le lit à chaque démarrage, le front au moment du build. Il doit être lisible par l'utilisateur système du service.

3. Lancer l'installation, **sans sudo** :

   ```bash
   ./installation/install.sh
   ```

   Le script installe les dépendances du back et du front, crée la base si `create_db: true`, applique les migrations et construit le front.

4. Installer le service systemd et la configuration nginx avec les commandes `sudo` affichées à la fin du script.

## Mise à jour

```bash
git pull
./installation/install.sh
sudo systemctl restart intranet
```
