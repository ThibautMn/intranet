<script setup>
import { ref, watch } from 'vue'

import api from '@/core/api'
import { formatJourHeure } from '@/core/dates'
import { titreOnglet } from '@/core/onglet'
import { useAuthStore } from '@/store/auth'
import { adressePage } from './pages'
import ContenuMd from '@/components/ContenuMd.vue'

const auth = useAuthStore()

const props = defineProps({
  slug: { type: String, required: true }
})

const page = ref(null)
// 'charge' | 'ok' | 'absente' | 'erreur'
const etat = ref('charge')

watch(() => props.slug, async (slug) => {
  etat.value = 'charge'
  try {
    page.value = (await api.get(adressePage(slug))).data
    etat.value = 'ok'
    titreOnglet(page.value.titre)
  } catch (err) {
    page.value = null
    etat.value = err.response?.status === 404 ? 'absente' : 'erreur'
  }
}, { immediate: true })
</script>

<template>
  <article v-if="etat === 'ok'" class="text-content carte">
    <ContenuMd :html="page.html" />
    <footer class="page-footer">
      <span class="discret">
        Dernière modification le {{ formatJourHeure(page.date_modification) }}
        <template v-if="page.auteur_modification">par {{ page.auteur_modification }}</template>
      </span>
      <Button
        as="router-link"
        v-if="auth.estConnecte"
        class="print-hidden" outlined size="small"
        icon="pi pi-pencil"
        label="Modifier cette page"
        :to="{ name: 'edition-page', params: { slug } }"
      />
    </footer>
  </article>

  <div v-else-if="etat === 'charge'" class="chargement">
    <ProgressSpinner aria-label="Chargement" />
  </div>

  <div v-else-if="etat === 'absente'" class="carte absente">
    <i class="pi pi-compass" aria-hidden="true" />
    <h1>Cette page n'existe pas !</h1>
    <p>Si vous avez entré directement l'adresse, vérifiez qu'il n'y a pas de coquille.</p>
    <p>Si vous avez suivi un lien, alors ce lien était cassé. Merci de le signaler.</p>
    <p v-if="auth.estConnecte">
      <Button as="router-link" icon="pi pi-plus" label="Créer cette page" :to="{ name: 'edition-page', params: { slug } }" />
    </p>
  </div>

  <Message v-else-if="etat === 'erreur'" severity="error" :closable="false">
    La page n'a pas pu être chargée. Réessayez dans un instant.
  </Message>
</template>

<style scoped>
.text-content :deep(h1) {
  padding-bottom: 0.4em;
  border-bottom: 1px solid var(--p-content-border-color);
}

.text-content :deep(h1:first-of-type) {
  margin-top: 0;
  border-bottom: 3px solid var(--orange-pnc);
}

.text-content :deep(h2) {
  padding-bottom: 0.3em;
  border-bottom: 1px solid var(--p-content-border-color);
}

.text-content :deep(img) {
  display: block;
  margin: 2rem auto;
  border-radius: 6px;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.15);
}

.page-footer {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: center;
  justify-content: space-between;
  margin-top: 4rem;
  padding-top: 1rem;
  border-top: 1px solid var(--p-content-border-color);
}

.absente {
  text-align: center;
}

.absente > i {
  margin-top: 1rem;
  color: var(--orange-pnc);
  font-size: 3rem;
}
</style>
