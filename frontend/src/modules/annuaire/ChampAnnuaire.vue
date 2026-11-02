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

const champ = ref(null)

// Navigation circulaire : ↓ sur le dernier choix → premier, ↑ sur le premier → dernier.
function boucle (event) {
  const cmp = champ.value
  const dernier = suggestions.value.length - 1
  if (!cmp || !cmp.overlayVisible || dernier < 0 || event.altKey) return
  const idx = cmp.focusedOptionIndex
  let cible = -1
  if (event.code === 'ArrowDown' && idx === dernier) cible = 0
  else if (event.code === 'ArrowUp' && idx === 0) cible = dernier
  if (cible < 0) return
  cmp.changeFocusedOptionIndex(event, cible)
  event.preventDefault()
  event.stopPropagation()
}

function choisit ({ value }) {
  saisie.value = ''
  emit('choisi', value)
}
</script>

<template>
  <AutoComplete
    ref="champ"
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
    @keydown.capture="boucle"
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
