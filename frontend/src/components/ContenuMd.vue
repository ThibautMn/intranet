<script setup>
import { useRouter } from 'vue-router'
import { cheminUpload } from '@/core/fichiers'

// Affiche le contenu HTML d'une page ou d'une brève, tel que le back le renvoie.
defineProps({
  html: { type: String, default: '' }
})

const router = useRouter()

// Les liens vers d'autres pages de l'intranet passent par le routeur (pas de
// rechargement), ceux vers un fichier téléversé l'affichent dans le site
// (route fichier) ; liens externes, autres fichiers statiques et ancres gardent
// le comportement normal du navigateur.
function suitLien (event) {
  if (event.defaultPrevented || event.button !== 0) return
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
  const lien = event.target.closest('a[href]')
  if (!lien || lien.target === '_blank' || lien.hasAttribute('download')) return
  if (lien.origin !== window.location.origin) return
  const chemin = cheminUpload(lien.pathname)
  if (chemin !== null) {
    event.preventDefault()
    router.push('/fichier/' + chemin)
    return
  }
  if (lien.pathname.startsWith('/static/')) return
  if (lien.pathname === window.location.pathname && lien.hash) return
  event.preventDefault()
  router.push(lien.pathname + lien.search + lien.hash)
}
</script>

<template>
  <!-- eslint-disable-next-line vue/no-v-html -->
  <div class="contenu-md" @click="suitLien" v-html="html" />
</template>
