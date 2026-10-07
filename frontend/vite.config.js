import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    port: 5173,
    host: 'localhost',
    // les fichiers téléversés, liés depuis les pages en /static/upload/…, sont
    // servis par le back en développement (par nginx en production)
    proxy: {
      '/static/upload': 'http://127.0.0.1:5001'
    }
  },
  build: {
    outDir: 'dist'
  }
})
