<script setup>
import { ref, watch } from 'vue'

import api from '@/core/api'
import { formatJourHeure } from '@/core/dates'
import { useAuthStore } from '@/store/auth'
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
    page.value = (await api.get('/pages/' + encodeURIComponent(slug))).data
    etat.value = 'ok'
    document.title = page.value.titre + ' — Intranet'
  } catch (err) {
    page.value = null
    etat.value = err.response?.status === 404 ? 'absente' : 'erreur'
  }
}, { immediate: true })
</script>

<template>
  <article v-if="etat === 'ok'" class="text-content">
    <ContenuMd :html="page.html" />
    <footer class="page-footer">
      Dernière modification le {{ formatJourHeure(page.date_modification) }}
      <template v-if="page.auteur_modification">par {{ page.auteur_modification }}</template>
      <p v-if="auth.estConnecte" class="print-hidden">
        <router-link class="bouton" :to="{ name: 'edition-page', params: { slug } }">Modifier cette page</router-link>
      </p>
    </footer>
  </article>

  <div v-else-if="etat === 'absente'" class="message">
    <h1>Cette page n'existe pas !</h1>
    <p>Si vous avez entré directement l'adresse, vérifiez qu'il n'y a pas de coquille.</p>
    <p>Si vous avez suivi un lien, alors ce lien était cassé. Merci de le signaler.</p>
    <p v-if="auth.estConnecte">
      <router-link class="bouton" :to="{ name: 'edition-page', params: { slug } }">Créer cette page</router-link>
    </p>
  </div>

  <p v-else-if="etat === 'erreur'" class="message" role="alert">
    La page n'a pas pu être chargée. Réessayez dans un instant.
  </p>
</template>

<style scoped>
.text-content :deep(h1) {
  color: var(--schiste);
  text-shadow: 2px 2px 2px var(--granit);
  border-bottom: 1px solid var(--granit);
}

.text-content :deep(h1:first-of-type) {
  margin-top: 0;
}

.text-content :deep(h2) {
  border-bottom: 1px solid var(--granit);
}

.text-content :deep(img) {
  display: block;
  margin: 2rem auto;
  border: 2px solid var(--granit);
  box-shadow: 5px 5px 5px var(--granit);
}

.page-footer {
  margin-top: 6em;
  padding: 2em;
  text-align: right;
}
</style>
