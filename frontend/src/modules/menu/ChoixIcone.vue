<script setup>
import { PrimeIcons } from '@primevue/core/api'

// Choix d'une icône PrimeIcons ; v-model = classe 'pi pi-xxx' (null si aucune)
const icone = defineModel({ type: String, default: null })

const icones = Object.values(PrimeIcons).sort()
</script>

<template>
  <Select
    v-model="icone"
    :options="icones"
    filter show-clear
    size="small"
    placeholder="Icône"
    aria-label="Icône"
    class="choix-icone"
  >
    <template #value="{ value, placeholder }">
      <span v-if="value"><i :class="value" aria-hidden="true" /> {{ value.slice(6) }}</span>
      <span v-else>{{ placeholder }}</span>
    </template>
    <template #option="{ option }">
      <i :class="option" aria-hidden="true" />&nbsp; {{ option.slice(6) }}
    </template>
  </Select>
</template>

<style scoped>
.choix-icone {
  width: 13rem;
}
</style>
