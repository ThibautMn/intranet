<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { cibleAncre } from '@/core/ancres'
import { cheminUpload } from '@/core/fichiers'

// Affiche le contenu HTML d'une page ou d'une brève, tel que le back le renvoie.
const props = defineProps({
  html: { type: String, default: '' }
})

const route = useRoute()
const router = useRouter()
const racine = ref(null)

// Arrivée sur une adresse « /page#ancre » : le contenu est chargé après la
// navigation, c'est donc à son affichage que l'on descend jusqu'à l'ancre.
function rejointAncre () {
  cibleAncre(racine.value, route.hash)?.scrollIntoView()
}

onMounted(rejointAncre)
watch(() => props.html, rejointAncre, { flush: 'post' })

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
  <div ref="racine" class="contenu-md" @click="suitLien" v-html="html" />
</template>
