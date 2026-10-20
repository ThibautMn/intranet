<script setup>
// Vignette d'une application : son icône (PrimeIcons ou Font Awesome) dans un carré arrondi.
// Utilisée par les bandes de l'accueil et par leur éditeur.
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
  flex: 0 0 3rem;
  align-items: center;
  justify-content: center;
  height: 3rem;
  border-radius: 10px;
  background-color: var(--p-primary-50);
  color: var(--p-primary-600);
  transition: background-color 0.2s, color 0.2s;
}

.vignette i {
  font-size: 1.5rem;
}
</style>
