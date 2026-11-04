<script setup>
import { ref } from 'vue'

import { envoieFichier } from '@/core/api'

const props = defineProps({
  // adresse de l'API qui reçoit le fichier
  adresse: { type: String, required: true },
  libelle: { type: String, default: 'Ajouter un fichier' },
  accept: { type: String, default: undefined }
})

// envoye : données de la réponse ; echec : l'erreur axios
const emit = defineEmits(['envoye', 'echec'])

const televerseur = ref(null)
// progression du téléversement en cours (null : aucun)
const progression = ref(null)

// appelé par le composant FileUpload dès qu'un fichier est choisi
async function televerse (event) {
  const fichier = event.files[0]
  if (!fichier) return
  progression.value = 0
  try {
    const data = await envoieFichier(props.adresse, fichier, {
      onUploadProgress: (e) => { progression.value = e.total ? Math.round(e.loaded / e.total * 100) : null }
    })
    emit('envoye', data)
  } catch (err) {
    emit('echec', err)
  } finally {
    progression.value = null
    televerseur.value?.clear()
  }
}
</script>

<template>
  <div class="televersement-fichier">
    <FileUpload
      ref="televerseur"
      mode="basic"
      name="fichier"
      :accept="accept"
      :choose-label="libelle"
      choose-icon="pi pi-upload"
      custom-upload
      auto
      :disabled="progression !== null"
      @uploader="televerse"
    />
    <ProgressBar v-if="progression !== null" :value="progression" />
  </div>
</template>

<style scoped>
.televersement-fichier {
  display: flex;
  gap: 1rem;
  align-items: center;
  flex-wrap: wrap;
}

.televersement-fichier :deep(.p-progressbar) {
  flex: 1;
  min-width: 10rem;
}
</style>
