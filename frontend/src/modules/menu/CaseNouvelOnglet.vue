<script setup>
// Case « nouvel onglet » d'un lien de menu (champ open_ext).
const ouvreOnglet = defineModel({ type: Boolean, default: false })
</script>

<template>
  <label class="onglet"><Checkbox v-model="ouvreOnglet" binary /> nouvel onglet</label>
</template>

<style scoped>
.onglet {
  display: flex;
  gap: 0.4rem;
  align-items: center;
  white-space: nowrap;
}
</style>
