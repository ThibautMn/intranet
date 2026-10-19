<script setup>
// Affiche, selon l'état donné par useChargement (core/chargement.js), le
// sablier, le message d'erreur, le message d'absence (si `absent` est fourni)
// ou le contenu (slot par défaut, qui reçoit l'état 'absent' sans message).
defineProps({
  etat: { type: String, required: true },
  erreur: { type: String, required: true },
  absent: { type: String, default: '' },
  libelle: { type: String, default: 'Chargement' }
})
</script>

<template>
  <div v-if="etat === 'charge'" class="chargement">
    <ProgressSpinner :aria-label="libelle" />
  </div>
  <Message v-else-if="etat === 'erreur'" severity="error" :closable="false">{{ erreur }}</Message>
  <Message v-else-if="etat === 'absent' && absent" severity="warn" :closable="false">{{ absent }}</Message>
  <slot v-else />
</template>
