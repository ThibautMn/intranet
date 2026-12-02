import { readFileSync } from 'node:fs'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { parse } from 'yaml'

// toute la configuration vient de installation/config_installation.yaml
const conf = parse(
  readFileSync(new URL('../installation/config_installation.yaml', import.meta.url), 'utf-8')
)

// adresse du Nextcloud « Échange » (liens de vidéos reconnus par l'éditeur) :
// echange_url, à défaut le serveur du document de découverte OpenID
const adresseEchange = conf.echange_url || conf.oidc_discovery_url || ''

// module virtuel 'virtual:icones-tabler' : les icônes au trait de Tabler Icons
// (la police des icônes pleines n'est pas chargée), lues au build dans sa CSS,
// avec leurs mots-clés tirés des métadonnées (2 Mo, qu'on ne veut pas dans le bundle)
// [{ classe: 'ti ti-binoculars', nom: 'binoculars', termes: 'binoculars search find …' }]
function iconesTabler() {
  const id = 'virtual:icones-tabler'
  const lit = (chemin) => readFileSync(new URL(`./node_modules/@tabler/${chemin}`, import.meta.url), 'utf-8')
  return {
    name: 'icones-tabler',
    resolveId: (source) => (source === id ? '\0' + id : null),
    load(source) {
      if (source !== '\0' + id) return null
      const meta = JSON.parse(lit('icons/icons.json'))
      const noms = [...lit('icons-webfont/dist/tabler-icons.css').matchAll(/^\.ti-([a-z0-9-]+):before/gm)]
      const icones = noms.map(([, nom]) => ({
        classe: `ti ti-${nom}`,
        nom,
        termes: [nom, ...(meta[nom]?.tags || [])].join(' ').toLowerCase()
      }))
      return `export default ${JSON.stringify(icones)}`
    }
  }
}

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue(), iconesTabler()],
  define: {
    __SERVER__: JSON.stringify(conf.api_url || conf.public_url + '/api'),
    __ECHANGE__: JSON.stringify(adresseEchange ? new URL(adresseEchange).origin : '')
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    port: conf.front_dev_port || 5173,
    host: conf.front_dev_host || 'localhost',
    // les fichiers téléversés, liés depuis les pages en /static/upload/…, sont
    // servis par le back en développement (par nginx en production)
    proxy: {
      '/static/upload': `http://${conf.back_listen_ip || '127.0.0.1'}:${conf.back_port || 5001}`
    }
  },
  build: {
    outDir: 'dist',
    // les deux seuls blocs au-dessus de 500 ko sont connus : le socle (Vue, PrimeVue
    // et son thème, ~830 ko) et la liste des icônes Tabler (~780 ko de données, chargée
    // à la demande avec les éditeurs) ; on relève le seuil pour que tout nouvel
    // alourdissement reste signalé
    chunkSizeWarningLimit: 900
  }
})
