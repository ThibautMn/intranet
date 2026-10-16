<script setup>
import { onMounted, ref } from 'vue'

import api from '@/core/api'
import { formatJour } from '@/core/dates'

const creees = ref([])
const modifiees = ref([])
// 'charge' | 'ok' | 'erreur'
const etat = ref('charge')

onMounted(async () => {
  try {
    const data = (await api.get('/pages/mes-pages')).data
    creees.value = data.creees
    modifiees.value = data.modifiees
    etat.value = 'ok'
  } catch (err) {
    etat.value = 'erreur'
  }
})
</script>

<template>
  <section class="carte">
    <h1>Mes pages</h1>

    <div v-if="etat === 'charge'" class="chargement">
      <ProgressSpinner aria-label="Chargement" />
    </div>
    <Message v-else-if="etat === 'erreur'" severity="error" :closable="false">
      La liste n'a pas pu être chargée. Réessayez dans un instant.
    </Message>

    <template v-else>
      <p class="discret">
        Une page <Tag severity="warn" icon="pi pi-link" value="orpheline" /> n'est accessible
        par aucun lien de l'intranet : ni depuis une autre page, ni depuis une brève, ni depuis le menu
        (la liste des dernières mises à jour ne compte pas).
      </p>

      <h2><i class="pi pi-file-plus" aria-hidden="true" /> Pages que j'ai créées ({{ creees.length }})</h2>
      <Message v-if="!creees.length" severity="info" :closable="false">
        Vous n'avez encore créé aucune page.
      </Message>
      <DataTable v-else :value="creees" data-key="id" sort-field="date_creation" :sort-order="-1" striped-rows>
        <Column field="titre" header="Page" sortable>
          <template #body="{ data }">
            <router-link :to="{ name: 'page', params: { slug: data.slug } }">{{ data.titre }}</router-link>
            <Tag
              v-if="data.orpheline"
              v-tooltip.top="'Aucun lien de l\'intranet (autres pages, brèves, menu) ne mène à cette page'"
              class="orpheline" severity="warn" icon="pi pi-link" value="orpheline"
            />
          </template>
        </Column>
        <Column field="date_creation" header="Créée le" sortable>
          <template #body="{ data }">{{ formatJour(data.date_creation) }}</template>
        </Column>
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

      <h2><i class="pi pi-pencil" aria-hidden="true" /> Pages que j'ai modifiées ({{ modifiees.length }})</h2>
      <p class="discret">
        Seules les cinq dernières versions de chaque page sont conservées :
        une modification plus ancienne n'apparaît pas ici.
      </p>
      <Message v-if="!modifiees.length" severity="info" :closable="false">
        Aucune page modifiée.
      </Message>
      <DataTable v-else :value="modifiees" data-key="id" sort-field="date_ma_modification" :sort-order="-1" striped-rows>
        <Column field="titre" header="Page" sortable>
          <template #body="{ data }">
            <router-link :to="{ name: 'page', params: { slug: data.slug } }">{{ data.titre }}</router-link>
            <Tag
              v-if="data.orpheline"
              v-tooltip.top="'Aucun lien de l\'intranet (autres pages, brèves, menu) ne mène à cette page'"
              class="orpheline" severity="warn" icon="pi pi-link" value="orpheline"
            />
          </template>
        </Column>
        <Column field="date_ma_modification" header="Ma dernière modification" sortable>
          <template #body="{ data }">{{ formatJour(data.date_ma_modification) }}</template>
        </Column>
        <Column field="date_modification" header="Dernière modification" sortable>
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

<style scoped>
h2 {
  margin-top: 2rem;
  padding-bottom: 0.4rem;
  border-bottom: 1px solid var(--p-content-border-color);
  font-size: 1.15rem;
}

.orpheline {
  margin-left: 0.5rem;
  vertical-align: middle;
}

h2 i {
  margin-right: 0.3rem;
  color: var(--orange-pnc);
}
</style>
