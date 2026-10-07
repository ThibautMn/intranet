<script setup>
import { onMounted, ref } from 'vue'

import api from '@/core/api'
import { formatJourHeure } from '@/core/dates'

const pages = ref([])

onMounted(async () => {
  try {
    pages.value = (await api.get('/pages/', { params: { signalees: 5 } })).data
  } catch (err) {
    pages.value = []
  }
})
</script>

<template>
  <aside class="last-updates print-hidden">
    <template v-if="pages.length">
      <h1>Dernières mises à jour</h1>
      <div v-for="page in pages" :key="page.id">
        <h2>{{ formatJourHeure(page.date_signalement) }}</h2>
        <p>
          <router-link :to="{ name: 'page', params: { slug: page.slug } }">{{ page.titre }}</router-link>
        </p>
      </div>
    </template>
  </aside>
</template>

<style scoped>
h1 {
  font-size: 1.2em;
}

h2 {
  margin: 1em 0 0;
  padding: 0 0.3em;
  font-size: 1.05em;
  background-color: var(--calcaire);
}

p {
  margin: 0.3em 0 0;
}
</style>
