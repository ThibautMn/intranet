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
  <aside v-if="pages.length" class="last-updates carte print-hidden">
    <h1><i class="pi pi-history" aria-hidden="true" /> Dernières mises à jour</h1>
    <ul>
      <li v-for="page in pages" :key="page.id">
        <router-link :to="{ name: 'page', params: { slug: page.slug } }">{{ page.titre }}</router-link>
        <span class="discret">{{ formatJourHeure(page.date_signalement) }}</span>
      </li>
    </ul>
  </aside>
</template>

<style scoped>
.last-updates {
  position: sticky;
  top: calc(var(--hauteur-menu) + 1rem);
  flex: 0 0 24rem;
  padding: 1.2rem 1.3rem;
}

h1 {
  margin: 0 0 0.8rem;
  font-size: 1.2rem;
}

h1 i {
  margin-right: 0.3rem;
  color: var(--orange-pnc);
}

ul {
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  display: flex;
  flex-direction: column;
  padding: 0.6rem 0;
  border-top: 1px solid var(--p-content-border-color);
  font-size: 1.1rem;
}

li a {
  font-weight: 500;
  text-decoration: none;
}

li .discret {
  font-size: 1rem;
}

li a:hover {
  text-decoration: underline;
}

@media (max-width: 900px) {
  .last-updates {
    position: static;
    flex-basis: auto;
  }
}
</style>
