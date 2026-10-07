<script setup>
import { computed, ref, watch } from 'vue'

import api from '@/core/api'
import { formatJour } from '@/core/dates'
import ContenuMd from '@/components/ContenuMd.vue'

const props = defineProps({
  depot: { type: String, required: true }
})

const PAR_PAGE = 10

const breves = ref([])
const total = ref(0)
const charge = ref(false)
const erreur = ref(false)

const reste = computed(() => total.value - breves.value.length)

async function chargeSuite () {
  charge.value = true
  erreur.value = false
  try {
    const { data } = await api.get('/breves/' + encodeURIComponent(props.depot), {
      params: { limite: PAR_PAGE, debut: breves.value.length }
    })
    breves.value.push(...data.breves)
    total.value = data.total
  } catch (err) {
    erreur.value = true
  } finally {
    charge.value = false
  }
}

watch(() => props.depot, () => {
  breves.value = []
  total.value = 0
  chargeSuite()
}, { immediate: true })
</script>

<template>
  <div class="breves-container">
    <p v-if="erreur" class="message" role="alert">Les brèves n'ont pas pu être chargées.</p>
    <div v-else-if="!charge && !breves.length" class="message">
      <h1>Aucune brève n'a encore été postée sur le fil « {{ depot }} ».</h1>
    </div>

    <article v-for="breve in breves" :key="breve.id" class="breve">
      <header>
        <h1 class="breve-title">{{ breve.titre }}</h1>
        <p class="breve-subtitle">
          <template v-if="breve.auteur">Par {{ breve.auteur }}, le </template>
          <template v-else>Le </template>{{ formatJour(breve.date_publication) }}
        </p>
      </header>
      <ContenuMd class="breve-text" :html="breve.html" />
    </article>

    <p v-if="reste > 0" class="print-hidden">
      <button type="button" :disabled="charge" @click="chargeSuite">
        Voir les brèves plus anciennes ({{ reste }})
      </button>
    </p>
  </div>
</template>

<style scoped>
.breve {
  margin: 0 0 1.5em;
  padding: 0.3em;
  border-bottom: 20px solid var(--calcaire);
}

.breve-title {
  margin: 0;
  font-size: 2em;
}

.breve-subtitle {
  margin: 0 0 1em;
  border-bottom: 1px solid var(--granit);
}

.breve-text {
  margin-left: 2em;
}

.breve-text :deep(h1),
.breve-text :deep(h2) {
  text-decoration: underline;
}
</style>
