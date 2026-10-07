import { readFileSync } from 'node:fs'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { parse } from 'yaml'

// toute la configuration vient de installation/config_installation.yaml
const conf = parse(
  readFileSync(new URL('../installation/config_installation.yaml', import.meta.url), 'utf-8')
)

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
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
