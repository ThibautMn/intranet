<script setup>
import { useRouter } from 'vue-router'

// Affiche le contenu HTML d'une page ou d'une brève, tel que le back le renvoie.
defineProps({
  html: { type: String, default: '' }
})

const router = useRouter()

// Les liens vers d'autres pages de l'intranet passent par le routeur (pas de
// rechargement) ; liens externes, fichiers et ancres gardent le comportement
// normal du navigateur.
function suitLien (event) {
  if (event.defaultPrevented || event.button !== 0) return
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
  const lien = event.target.closest('a[href]')
  if (!lien || lien.target === '_blank' || lien.hasAttribute('download')) return
  if (lien.origin !== window.location.origin) return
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
