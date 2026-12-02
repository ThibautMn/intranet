// URL de l'API back-end, sans / final. Lue par vite.config.js dans
// installation/config_installation.yaml (api_url, à défaut <public_url>/api).
export const SERVER = __SERVER__

// origine du Nextcloud « Échange » (vide : non configuré). Lue par
// vite.config.js (echange_url, à défaut le serveur d'oidc_discovery_url).
export const ECHANGE = __ECHANGE__
