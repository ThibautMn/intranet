<script setup>
import { ref } from 'vue'
import AutoComplete from 'primevue/autocomplete'

import api from '@/core/api'

// Champ de recherche de l'annuaire : suggère les entités dont le nom contient
// les mots saisis, et émet `choisi` avec celle qu'on sélectionne.
defineProps({
  placeholder: { type: String, default: 'Chercher un contact, un groupe…' },
  ariaLabel: { type: String, default: "Chercher dans l'annuaire" }
})
const emit = defineEmits(['choisi'])

const saisie = ref('')
const suggestions = ref([])

async function cherche ({ query }) {
  const q = query.trim()
  if (q.length < 2) {
    suggestions.value = []
    return
  }
  try {
    suggestions.value = (await api.get('/annuaire/entites/' + encodeURIComponent(q))).data
  } catch (err) {
    suggestions.value = []
  }
}

function choisit ({ value }) {
  saisie.value = ''
  emit('choisi', value)
}
</script>

<template>
  <AutoComplete
    v-model="saisie"
    :suggestions="suggestions"
    option-label="label"
    :placeholder="placeholder"
    :aria-label="ariaLabel"
    :min-length="2"
    :delay="250"
    auto-option-focus
    scroll-height="22rem"
    fluid
    @complete="cherche"
    @option-select="choisit"
  >
    <template #option="{ option }">
      <span class="suggestion">
        <strong>{{ option.label }}</strong>
        <small v-if="option.fonction">{{ option.fonction }}</small>
      </span>
    </template>
  </AutoComplete>
</template>

<style scoped>
.suggestion {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.suggestion small {
  color: var(--p-text-muted-color);
}
</style>
