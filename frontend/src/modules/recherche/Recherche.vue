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
  <section class="recherche">
    <h1>Recherche : « {{ q }} »</h1>

    <p v-if="etat === 'erreur'" class="message" role="alert">La recherche n'a pas abouti. Réessayez dans un instant.</p>
    <p v-else-if="etat === 'ok' && !resultats.pages.length && !resultats.breves.length" class="message">
      Aucun résultat. Essayez d'autres mots, avec leurs accents.
    </p>

    <template v-if="etat === 'ok' && resultats.pages.length">
      <h2>Pages ({{ resultats.pages.length }})</h2>
      <article v-for="page in resultats.pages" :key="page.slug" class="resultat">
        <h3><router-link :to="{ name: 'page', params: { slug: page.slug } }">{{ page.titre }}</router-link></h3>
        <!-- extrait échappé par le back, seuls les <mark> sont du HTML -->
        <!-- eslint-disable-next-line vue/no-v-html -->
        <p v-html="page.extrait" />
      </article>
    </template>

    <template v-if="etat === 'ok' && resultats.breves.length">
      <h2>Brèves ({{ resultats.breves.length }})</h2>
      <article v-for="breve in resultats.breves" :key="breve.id" class="resultat">
        <h3>
          <router-link :to="breve.depot === 'index' ? { name: 'accueil' } : { name: 'breves', params: { depot: breve.depot } }">
            {{ breve.titre }}
          </router-link>
          <small> — {{ formatJour(breve.date_publication) }}</small>
        </h3>
        <!-- eslint-disable-next-line vue/no-v-html -->
        <p v-html="breve.extrait" />
      </article>
    </template>
  </section>
</template>

<style scoped>
h1 {
  margin-top: 0;
}

h2 {
  border-bottom: 1px solid var(--granit);
}

.resultat h3 {
  margin: 1em 0 0.2em;
}

.resultat p {
  margin: 0;
}

small {
  font-weight: normal;
}
</style>
