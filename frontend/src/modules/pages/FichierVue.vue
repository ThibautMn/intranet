<script setup>
import { computed, watch } from 'vue'
import { useChargement } from '@/core/chargement'
import { estIsole, genreFichier, urlUpload } from '@/core/fichiers'
import { titreOnglet } from '@/core/onglet'
import EtatChargement from '@/components/EtatChargement.vue'
import ApercuDocx from './ApercuDocx.vue'

// Fichier téléversé (static/upload/…) affiché dans le site, sous le menu et le
// bandeau, au lieu de quitter l'intranet. Les liens du contenu y mènent (ContenuMd).
const props = defineProps({
  // chemin sous static/upload/, décodé (ex. « ma-page/compte rendu.pdf »)
  chemin: { type: String, required: true }
})

const url = computed(() => urlUpload(props.chemin))
const nom = computed(() => props.chemin.split('/').pop())
const genre = computed(() => genreFichier(nom.value))

const { etat, charge } = useChargement()

watch(url, (adresse) => {
  titreOnglet(nom.value)
  charge(async () => {
    const reponse = await fetch(adresse, { method: 'HEAD' })
    // même forme qu'une erreur axios, pour que le 404 donne l'état 'absent'
    if (!reponse.ok) throw Object.assign(new Error(reponse.statusText), { response: reponse })
  }, { absent: true })
}, { immediate: true })
</script>

<template>
  <article class="carte fichier">
    <header class="entete">
      <h1><i class="pi pi-file" aria-hidden="true" /> {{ nom }}</h1>
      <span v-if="etat === 'ok'" class="outils print-hidden">
        <!-- un docx ouvert à son adresse serait seulement téléchargé -->
        <Button v-if="genre !== 'docx'" as="a" :href="url" target="_blank" rel="noopener" outlined size="small" icon="pi pi-external-link" label="Nouvel onglet" />
        <Button as="a" :href="url" :download="nom" size="small" icon="pi pi-download" label="Télécharger" />
      </span>
    </header>

    <EtatChargement
      :etat="etat"
      erreur="Le fichier n'a pas pu être chargé. Réessayez dans un instant."
      absent="Ce fichier n'existe pas ou plus. Si vous avez suivi un lien, merci de le signaler."
    >
      <img v-if="genre === 'image'" :src="url" :alt="nom" class="apercu">
      <video v-else-if="genre === 'video'" :src="url" controls class="apercu" />
      <audio v-else-if="genre === 'son'" :src="url" controls class="son" />
      <iframe v-else-if="genre === 'document'" :src="url" :title="nom" :sandbox="estIsole(nom) ? '' : null" class="cadre" />
      <ApercuDocx v-else-if="genre === 'docx'" :key="url" :url="url" :nom="nom" />
      <p v-else class="discret">
        Ce type de fichier ne peut pas être affiché dans le navigateur : téléchargez-le pour l'ouvrir.
      </p>
    </EtatChargement>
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
