import { readFileSync } from 'node:fs'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { parse } from 'yaml'

// toute la configuration vient de installation/config_installation.yaml
const conf = parse(
  readFileSync(new URL('../installation/config_installation.yaml', import.meta.url), 'utf-8')
)

// module virtuel 'virtual:icones-fa' : les icônes de Font Awesome Free, lues
// dans ses métadonnées au build (5 Mo, qu'on ne veut pas dans le bundle)
// [{ classe: 'fa-solid fa-house', nom: 'house', termes: 'house abode home …' }]
const PREFIXES_FA = { solid: 'fa-solid', regular: 'fa-regular', brands: 'fa-brands' }

function iconesFontAwesome() {
  const id = 'virtual:icones-fa'
  return {
    name: 'icones-fa',
    resolveId: (source) => (source === id ? '\0' + id : null),
    load(source) {
      if (source !== '\0' + id) return null
      const familles = JSON.parse(readFileSync(new URL(
        './node_modules/@fortawesome/fontawesome-free/metadata/icon-families.json', import.meta.url
      ), 'utf-8'))
      const icones = []
      for (const [nom, icone] of Object.entries(familles)) {
        const termes = [nom, icone.label, ...(icone.search?.terms || [])].join(' ').toLowerCase()
        for (const { family, style } of icone.familyStylesByLicense?.free || []) {
          if (family === 'classic' && PREFIXES_FA[style]) {
            icones.push({ classe: `${PREFIXES_FA[style]} fa-${nom}`, nom, termes })
          }
        }
      }
      return `export default ${JSON.stringify(icones)}`
    }
  }
}

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue(), iconesFontAwesome()],
  define: {
    __SERVER__: JSON.stringify(conf.api_url || conf.public_url + '/api')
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
    outDir: 'dist'
  }
})
