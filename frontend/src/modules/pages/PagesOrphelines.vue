<script setup>
import { onMounted, ref } from 'vue'

import api from '@/core/api'
import { formatJour } from '@/core/dates'

const pages = ref([])
// 'charge' | 'ok' | 'erreur'
const etat = ref('charge')

onMounted(async () => {
  try {
    pages.value = (await api.get('/pages/orphelines')).data
    etat.value = 'ok'
  } catch (err) {
    etat.value = 'erreur'
  }
})
</script>

<template>
  <section class="carte">
    <h1>Pages orphelines</h1>

    <div v-if="etat === 'charge'" class="chargement">
      <ProgressSpinner aria-label="Chargement" />
    </div>
    <Message v-else-if="etat === 'erreur'" severity="error" :closable="false">
      La liste n'a pas pu être chargée. Réessayez dans un instant.
    </Message>

    <template v-else>
      <p class="discret">
        Pages accessibles par aucun lien de l'intranet : ni depuis une autre page, ni depuis une brève,
        ni depuis le menu (la liste des dernières mises à jour ne compte pas).
      </p>

      <Message v-if="!pages.length" severity="success" :closable="false">
        Aucune page orpheline.
      </Message>
      <DataTable v-else :value="pages" data-key="id" sort-field="date_modification" :sort-order="-1" striped-rows>
        <template #header>{{ pages.length }} page{{ pages.length > 1 ? 's' : '' }}</template>
        <Column field="titre" header="Page" sortable>
          <template #body="{ data }">
            <router-link :to="{ name: 'page', params: { slug: data.slug } }">{{ data.titre }}</router-link>
          </template>
        </Column>
        <Column field="auteur_creation" header="Créée par" sortable />
        <Column field="date_creation" header="Créée le" sortable>
          <template #body="{ data }">{{ formatJour(data.date_creation) }}</template>
        </Column>
        <Column field="auteur_modification" header="Modifiée par" sortable />
        <Column field="date_modification" header="Modifiée le" sortable>
          <template #body="{ data }">{{ formatJour(data.date_modification) }}</template>
        </Column>
        <Column header="" class="print-hidden">
          <template #body="{ data }">
            <Button
              as="router-link"
              v-tooltip.left="'Modifier cette page'"
              text rounded
              icon="pi pi-pencil"
              aria-label="Modifier cette page"
              :to="{ name: 'edition-page', params: { slug: data.slug } }"
            />
          </template>
        </Column>
      </DataTable>
    </template>
  </section>
</template>
