<script setup>
import { ref, watch } from 'vue'

import api from '@/core/api'
import { useChargement } from '@/core/chargement'
import { formatJour } from '@/core/dates'
import { routeDepot } from '@/modules/breves/breves'
import EtatChargement from '@/components/EtatChargement.vue'

const props = defineProps({
  q: { type: String, default: '' }
})

const resultats = ref({ pages: [], breves: [] })
const { etat, charge } = useChargement('ok')

watch(() => props.q, (q) => {
  if (!q.trim()) {
    resultats.value = { pages: [], breves: [] }
    etat.value = 'ok'
    return
  }
  charge(async () => {
    resultats.value = (await api.get('/recherche/', { params: { q } })).data
  })
}, { immediate: true })
</script>

<template>
  <section class="recherche carte">
    <h1>Recherche : « {{ q }} »</h1>

    <EtatChargement
      :etat="etat"
      erreur="La recherche n'a pas abouti. Réessayez dans un instant."
      libelle="Recherche en cours"
    >
      <Message v-if="!resultats.pages.length && !resultats.breves.length" severity="info" :closable="false">
        Aucun résultat. Essayez d'autres mots, avec leurs accents.
      </Message>

      <template v-if="resultats.pages.length">
        <h2 class="titre-section"><i class="pi pi-file" aria-hidden="true" /> Pages ({{ resultats.pages.length }})</h2>
        <article v-for="page in resultats.pages" :key="page.slug" class="resultat">
          <h3><router-link :to="{ name: 'page', params: { slug: page.slug } }">{{ page.titre }}</router-link></h3>
          <!-- extrait échappé par le back, seuls les <mark> sont du HTML -->
          <!-- eslint-disable-next-line vue/no-v-html -->
          <p v-html="page.extrait" />
        </article>
      </template>

      <template v-if="resultats.breves.length">
        <h2 class="titre-section"><i class="pi pi-megaphone" aria-hidden="true" /> Brèves ({{ resultats.breves.length }})</h2>
        <article v-for="breve in resultats.breves" :key="breve.id" class="resultat">
          <h3>
            <router-link :to="routeDepot(breve.depot)">
              {{ breve.titre }}
            </router-link>
            <small class="discret"> — {{ formatJour(breve.date_publication) }}</small>
          </h3>
          <!-- eslint-disable-next-line vue/no-v-html -->
          <p v-html="breve.extrait" />
        </article>
      </template>
    </EtatChargement>
  </section>
</template>

<style scoped>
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
