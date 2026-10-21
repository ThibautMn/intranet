<script setup>
// Vignette d'une application : son icône (PrimeIcons ou Tabler) dans un carré arrondi.
// Utilisée par les bandes de l'accueil et par leur éditeur ; ses tailles se règlent
// par les variables --taille-vignette et --taille-icone.
defineProps({
  icone: { type: String, default: null }
})
</script>

<template>
  <span class="vignette"><i :class="icone || 'pi pi-external-link'" aria-hidden="true" /></span>
</template>

<style scoped>
.vignette {
  display: flex;
  flex: 0 0 var(--taille-vignette, 3rem);
  align-items: center;
  justify-content: center;
  height: var(--taille-vignette, 3rem);
  border-radius: 10px;
  background-color: transparent;
  color: var(--p-primary-600);
  transition: background-color 0.2s, color 0.2s;
}

.vignette i {
  font-size: var(--taille-icone, 1.85rem);
}
</style>
