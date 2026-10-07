<script setup>
import { ref, watch } from 'vue'

import api from '@/core/api'
import ContenuMd from '@/components/ContenuMd.vue'

// Zone de saisie Markdown avec aperçu du rendu (calculé par le back).
const contenu = defineModel({ type: String, default: '' })

defineProps({
  id: { type: String, default: 'contenu' }
})

// onglet affiché : 'edition' ou 'apercu'
const onglet = ref('edition')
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
}

watch(onglet, (valeur) => {
  if (valeur === 'apercu') montreApercu()
})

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
    <router-link class="aide" :to="{ name: 'page', params: { slug: 'doc_intranet' } }" target="_blank">
      <i class="pi pi-question-circle" aria-hidden="true" /> Aide à la rédaction
    </router-link>

    <Tabs v-model:value="onglet">
      <TabList>
        <Tab value="edition">Édition</Tab>
        <Tab value="apercu">Aperçu</Tab>
      </TabList>
      <TabPanels>
        <TabPanel value="edition">
          <Textarea :id="id" v-model="contenu" spellcheck="true" @keydown.tab.exact.prevent="tabulation" />
        </TabPanel>
        <TabPanel value="apercu">
          <div class="apercu">
            <Message v-if="erreur" severity="error" :closable="false">L'aperçu n'a pas pu être calculé.</Message>
            <ContenuMd :html="html" />
          </div>
        </TabPanel>
      </TabPanels>
    </Tabs>
  </div>
</template>

<style scoped>
.editeur {
  position: relative;
}

.aide {
  position: absolute;
  top: 0.9rem;
  right: 0;
  z-index: 1;
  text-decoration: none;
}

.editeur :deep(.p-tabpanels) {
  padding: 0.8rem 0 0;
}

textarea {
  display: block;
  width: 100%;
  min-height: 32em;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.95em;
  tab-size: 4;
  resize: vertical;
}

.apercu {
  min-height: 32em;
  padding: 0.5rem 1.5rem;
  border: 1px solid var(--p-content-border-color);
  border-radius: 6px;
}
</style>
