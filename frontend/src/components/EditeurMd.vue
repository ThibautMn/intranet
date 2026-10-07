<script setup>
import { ref } from 'vue'

import api from '@/core/api'
import ContenuMd from '@/components/ContenuMd.vue'

// Zone de saisie Markdown avec aperçu du rendu (calculé par le back).
const contenu = defineModel({ type: String, default: '' })

defineProps({
  id: { type: String, default: 'contenu' }
})

const apercu = ref(false)
const html = ref('')
const erreur = ref(false)

async function montreApercu () {
  erreur.value = false
  try {
    html.value = (await api.post('/markdown', { contenu: contenu.value })).data.html
  } catch (err) {
    erreur.value = true
    html.value = ''
  }
  apercu.value = true
}

// la touche Tab insère une tabulation au lieu de quitter le champ
function tabulation (event) {
  const zone = event.target
  const debut = zone.selectionStart
  zone.setRangeText('\t', debut, zone.selectionEnd, 'end')
  contenu.value = zone.value
}
</script>

<template>
  <div class="editeur">
    <div class="onglets" role="tablist">
      <button type="button" role="tab" :aria-selected="!apercu" @click="apercu = false">Édition</button>
      <button type="button" role="tab" :aria-selected="apercu" @click="montreApercu">Aperçu</button>
      <router-link :to="{ name: 'page', params: { slug: 'doc_intranet' } }" target="_blank">Aide à la rédaction</router-link>
    </div>

    <textarea v-show="!apercu" :id="id" v-model="contenu" spellcheck="true" @keydown.tab.exact.prevent="tabulation" />
    <div v-show="apercu" class="apercu">
      <p v-if="erreur" class="erreur" role="alert">L'aperçu n'a pas pu être calculé.</p>
      <ContenuMd :html="html" />
    </div>
  </div>
</template>

<style scoped>
.onglets {
  display: flex;
  gap: 0.3em;
  align-items: center;
}

.onglets button {
  padding: 0.3em 1em;
  border: 1px solid #aaa;
  border-bottom: 0;
  border-radius: 4px 4px 0 0;
  background-color: #f2f2f2;
  cursor: pointer;
}

.onglets button[aria-selected="true"] {
  background-color: #fff;
  font-weight: bold;
}

.onglets a {
  margin-left: auto;
}

textarea {
  display: block;
  min-height: 32em;
  border-radius: 0 4px 4px 4px;
  font-family: monospace;
  font-size: 0.95em;
  tab-size: 4;
  resize: vertical;
}

.apercu {
  min-height: 32em;
  padding: 1em 1.5em;
  border: 1px solid #aaa;
  border-radius: 0 4px 4px 4px;
}
</style>
