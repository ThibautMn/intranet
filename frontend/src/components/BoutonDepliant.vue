<script setup>
// Bouton rond cerclé d'orange, réduit à son icône, dont le libellé se déplie
// au survol (« Modifier la page », « Ajouter une brève »). Avec `to`, c'est un
// lien ; sans, un bouton ordinaire (type="submit", @click… lui sont transmis).
// Le placement est laissé à la vue qui l'utilise.
defineProps({
  icone: { type: String, required: true },
  // version réduite
  petit: Boolean,
  libelle: { type: String, required: true },
  to: { type: [String, Object], default: undefined }
})
</script>

<template>
  <Button
    :as="to ? 'router-link' : 'BUTTON'" class="bouton-depliant" :class="{ petit }"
    rounded outlined :size="petit ? undefined : 'large'"
    :icon="icone" :label="libelle" :to="to"
  />
</template>

<style scoped>
.bouton-depliant {
  gap: 0;
  min-width: 3.5rem;
  min-height: 3.5rem;
  border-width: 2px;
  border-color: var(--orange-pnc);
  background: var(--p-content-background);
  color: var(--p-text-color);
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.15);
}

.bouton-depliant.petit {
  min-width: 2.75rem;
  min-height: 2.75rem;
}

.bouton-depliant:hover {
  border-color: var(--orange-pnc);
  background: var(--p-primary-50);
  color: var(--p-text-color);
}

.bouton-depliant :deep(.p-button-icon) {
  color: var(--orange-pnc);
  font-size: 1.9rem;
}

.bouton-depliant.petit :deep(.p-button-icon) {
  font-size: 1.4rem;
}

/* roue d'attente (prop `loading`), à la taille de l'icône qu'elle remplace */
.bouton-depliant :deep(svg.p-button-loading-icon) {
  width: 1.9rem;
  height: 1.9rem;
}

.bouton-depliant :deep(.p-button-label) {
  max-width: 0;
  overflow: hidden;
  white-space: nowrap;
  transition: max-width 0.25s ease, margin-left 0.25s ease;
}

.bouton-depliant:hover :deep(.p-button-label),
.bouton-depliant:focus-visible :deep(.p-button-label) {
  max-width: 12rem;
  margin-left: 0.5rem;
}

@media (prefers-reduced-motion: reduce) {
  .bouton-depliant :deep(.p-button-label) {
    transition: none;
  }
}
</style>
