<script setup>
// Lien d'un élément du menu ({label, target, open_ext}) : lien du navigateur
// vers une adresse externe, du routeur vers une page de l'intranet, ou simple
// texte pour un aperçu (éditeur de menu).
defineProps({
  lien: { type: Object, required: true },
  apercu: { type: Boolean, default: false }
})

function estExterne (lien) {
  return /^[a-z]+:/i.test(lien.target)
}

// l'ancien menu contient quelques cibles sans / initial
function chemin (lien) {
  return lien.target.startsWith('/') ? lien.target : '/' + lien.target
}
</script>

<template>
  <span v-if="apercu">{{ lien.label }}</span>
  <a v-else-if="estExterne(lien)" :href="lien.target" :target="lien.open_ext ? '_blank' : null" rel="noopener">{{ lien.label }}</a>
  <router-link v-else :to="chemin(lien)">{{ lien.label }}</router-link>
</template>
