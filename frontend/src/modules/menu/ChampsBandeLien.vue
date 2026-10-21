<script setup>
import ChoixIcone from '@/components/ChoixIcone.vue'

// Champs d'un lien de menu affichés dans les bandes de l'accueil : icône, description, notice.
// Plusieurs racines : le parent place les champs dans sa propre mise en page
// (classes .description et .notice, à cibler avec :deep).
const icone = defineModel('icone', { type: String, default: null })
const description = defineModel('description', { type: String, default: '' })
const notice = defineModel('notice', { type: String, default: '' })
</script>

<template>
  <ChoixIcone v-model="icone" />
  <InputText
    v-model="description"
    class="description"
    size="small"
    maxlength="300"
    placeholder="Description courte (deux lignes au plus)"
    aria-label="Description"
  />
  <InputText
    v-model="notice"
    class="notice"
    size="small"
    placeholder="Adresse de la notice (facultatif)"
    aria-label="Adresse de la notice"
  />
</template>
