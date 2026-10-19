<script setup>
// Bouton crayon ouvrant l'éditeur d'une page (colonne d'action des listes de pages).
defineProps({
  slug: { type: String, required: true }
})
</script>

<template>
  <Button
    as="router-link"
    v-tooltip.left="'Modifier cette page'"
    text rounded
    icon="pi pi-pencil"
    aria-label="Modifier cette page"
    :to="{ name: 'edition-page', params: { slug } }"
  />
</template>
