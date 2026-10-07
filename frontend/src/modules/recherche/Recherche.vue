<script setup>
import { ref, watch } from 'vue'

import api from '@/core/api'
import { formatJour } from '@/core/dates'

const props = defineProps({
  q: { type: String, default: '' }
})

const resultats = ref({ pages: [], breves: [] })
// 'charge' | 'ok' | 'erreur'
const etat = ref('ok')

watch(() => props.q, async (q) => {
  document.title = 'Recherche — Intranet'
  if (!q.trim()) {
    resultats.value = { pages: [], breves: [] }
    etat.value = 'ok'
    return
  }
  etat.value = 'charge'
  try {
    resultats.value = (await api.get('/recherche/', { params: { q } })).data
    etat.value = 'ok'
  } catch (err) {
    etat.value = 'erreur'
  }
}, { immediate: true })
</script>

<template>
  <section class="recherche carte">
    <h1>Recherche : « {{ q }} »</h1>

    <div v-if="etat === 'charge'" class="chargement">
      <ProgressSpinner aria-label="Recherche en cours" />
    </div>
    <Message v-else-if="etat === 'erreur'" severity="error" :closable="false">
      La recherche n'a pas abouti. Réessayez dans un instant.
    </Message>
    <Message v-else-if="!resultats.pages.length && !resultats.breves.length" severity="info" :closable="false">
      Aucun résultat. Essayez d'autres mots, avec leurs accents.
    </Message>

    <template v-if="etat === 'ok' && resultats.pages.length">
      <h2><i class="pi pi-file" aria-hidden="true" /> Pages ({{ resultats.pages.length }})</h2>
      <article v-for="page in resultats.pages" :key="page.slug" class="resultat">
        <h3><router-link :to="{ name: 'page', params: { slug: page.slug } }">{{ page.titre }}</router-link></h3>
        <!-- extrait échappé par le back, seuls les <mark> sont du HTML -->
        <!-- eslint-disable-next-line vue/no-v-html -->
        <p v-html="page.extrait" />
      </article>
    </template>

    <template v-if="etat === 'ok' && resultats.breves.length">
      <h2><i class="pi pi-megaphone" aria-hidden="true" /> Brèves ({{ resultats.breves.length }})</h2>
      <article v-for="breve in resultats.breves" :key="breve.id" class="resultat">
        <h3>
          <router-link :to="breve.depot === 'index' ? { name: 'accueil' } : { name: 'breves', params: { depot: breve.depot } }">
            {{ breve.titre }}
          </router-link>
          <small class="discret"> — {{ formatJour(breve.date_publication) }}</small>
        </h3>
        <!-- eslint-disable-next-line vue/no-v-html -->
        <p v-html="breve.extrait" />
      </article>
    </template>
  </section>
</template>

<style scoped>
h2 {
  margin-top: 2rem;
  padding-bottom: 0.4rem;
  border-bottom: 1px solid var(--p-content-border-color);
  font-size: 1.15rem;
}

h2 i {
  margin-right: 0.3rem;
  color: var(--orange-pnc);
}

.resultat {
  padding: 0.8rem 0;
}

.resultat + .resultat {
  border-top: 1px solid var(--p-content-border-color);
}

.resultat h3 {
  margin: 0 0 0.2em;
  font-size: 1.05rem;
}

.resultat h3 a {
  text-decoration: none;
}

.resultat h3 a:hover {
  text-decoration: underline;
}

.resultat p {
  margin: 0;
}

small {
  font-weight: normal;
}
</style>
