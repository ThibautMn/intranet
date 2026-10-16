<script setup>
import { computed, ref, watch } from 'vue'

// Fichier téléversé (static/upload/…) affiché dans le site, sous le menu et le
// bandeau, au lieu de quitter l'intranet. Les liens du contenu y mènent (ContenuMd).
const props = defineProps({
  // chemin sous static/upload/, décodé (ex. « ma-page/compte rendu.pdf »)
  chemin: { type: String, required: true }
})

const IMAGES = ['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'bmp', 'avif']
const VIDEOS = ['mp4', 'webm', 'ogv', 'mov']
const SONS = ['mp3', 'wav', 'oga', 'ogg', 'm4a', 'flac']
// affichés par le navigateur dans un cadre
const DOCUMENTS = ['pdf', 'txt', 'htm', 'html']

const url = computed(() => '/static/upload/' + props.chemin.split('/').map(encodeURIComponent).join('/'))
const nom = computed(() => props.chemin.split('/').pop())
const extension = computed(() => (nom.value.match(/\.([^.]+)$/)?.[1] || '').toLowerCase())
const genre = computed(() => {
  const ext = extension.value
  if (IMAGES.includes(ext)) return 'image'
  if (VIDEOS.includes(ext)) return 'video'
  if (SONS.includes(ext)) return 'son'
  if (DOCUMENTS.includes(ext)) return 'document'
  return 'autre'
})

// 'charge' | 'ok' | 'absent' | 'erreur'
const etat = ref('charge')

watch(url, async (adresse) => {
  etat.value = 'charge'
  document.title = nom.value + ' — Intranet'
  try {
    const reponse = await fetch(adresse, { method: 'HEAD' })
    etat.value = reponse.ok ? 'ok' : reponse.status === 404 ? 'absent' : 'erreur'
  } catch {
    etat.value = 'erreur'
  }
}, { immediate: true })
</script>

<template>
  <article class="carte fichier">
    <header class="entete">
      <h1><i class="pi pi-file" aria-hidden="true" /> {{ nom }}</h1>
      <span v-if="etat === 'ok'" class="outils print-hidden">
        <Button as="a" :href="url" target="_blank" rel="noopener" outlined size="small" icon="pi pi-external-link" label="Nouvel onglet" />
        <Button as="a" :href="url" :download="nom" size="small" icon="pi pi-download" label="Télécharger" />
      </span>
    </header>

    <div v-if="etat === 'charge'" class="chargement">
      <ProgressSpinner aria-label="Chargement" />
    </div>

    <Message v-else-if="etat === 'absent'" severity="warn" :closable="false">
      Ce fichier n'existe pas ou plus. Si vous avez suivi un lien, merci de le signaler.
    </Message>

    <Message v-else-if="etat === 'erreur'" severity="error" :closable="false">
      Le fichier n'a pas pu être chargé. Réessayez dans un instant.
    </Message>

    <template v-else>
      <img v-if="genre === 'image'" :src="url" :alt="nom" class="apercu">
      <video v-else-if="genre === 'video'" :src="url" controls class="apercu" />
      <audio v-else-if="genre === 'son'" :src="url" controls class="son" />
      <iframe v-else-if="genre === 'document'" :src="url" :title="nom" class="cadre" />
      <p v-else class="discret">
        Ce type de fichier ne peut pas être affiché dans le navigateur : téléchargez-le pour l'ouvrir.
      </p>
    </template>
  </article>
</template>

<style scoped>
/* route en pleine largeur : la marge droite est portée par la page (voir App.vue) */
@media (min-width: 901px) {
  .fichier {
    margin-right: 1.5rem;
  }
}

.entete {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1rem;
}

.entete h1 {
  margin: 0;
  font-size: 1.3rem;
  overflow-wrap: anywhere;
}

.entete h1 i {
  color: var(--orange-pnc);
}

.outils {
  display: flex;
  gap: 0.5rem;
}

.apercu {
  display: block;
  max-width: 100%;
  max-height: 85vh;
  margin: 0 auto;
}

.son {
  width: 100%;
}

.cadre {
  display: block;
  width: 100%;
  height: 85vh;
  border: 1px solid var(--p-content-border-color);
  border-radius: 6px;
}
</style>
