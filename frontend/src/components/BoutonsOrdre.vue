<script setup>
import { computed } from 'vue'

// Boutons Monter / Descendre / Supprimer d'un élément de liste ordonnée.
// Le bouton Supprimer n'apparaît que si le parent écoute `supprimer`.
// Le contenu du slot (un numéro de position…) se place entre les flèches.
const props = defineProps({
  premier: Boolean,
  dernier: Boolean,
  // boutons de taille normale plutôt que petits
  grand: Boolean,
  // déclaré en prop pour savoir si le parent écoute l'événement
  onSupprimer: Function
})
const emit = defineEmits(['monter', 'descendre'])

const taille = computed(() => props.grand ? undefined : 'small')
</script>

<template>
  <span class="boutons-ordre">
    <Button
      v-tooltip.top="'Monter'" icon="pi pi-arrow-up" severity="secondary" text rounded
      :size="taille" aria-label="Monter" :disabled="premier" @click="emit('monter')"
    />
    <slot />
    <Button
      v-tooltip.top="'Descendre'" icon="pi pi-arrow-down" severity="secondary" text rounded
      :size="taille" aria-label="Descendre" :disabled="dernier" @click="emit('descendre')"
    />
    <Button
      v-if="onSupprimer" v-tooltip.top="'Supprimer'" icon="pi pi-trash" severity="danger" text rounded
      :size="taille" aria-label="Supprimer" @click="onSupprimer()"
    />
  </span>
</template>

<style scoped>
.boutons-ordre {
  display: flex;
  align-items: center;
}
</style>
