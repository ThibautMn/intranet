<script setup>
import { computed, onMounted, ref } from 'vue'

import api from '@/core/api'
import { useChargement } from '@/core/chargement'
import { formatJour } from '@/core/dates'
import EtatChargement from '@/components/EtatChargement.vue'
import Onglets from '@/components/Onglets.vue'
import BoutonModifierPage from './BoutonModifierPage.vue'

// Une liste par onglet. Les deux listes ne diffèrent que par leurs textes et leurs colonnes de date ;
// la première date sert de tri par défaut (plus récente en tête).
const LISTES = [
  {
    cle: 'creees',
    icone: 'pi pi-file-plus',
    titre: "Pages que j'ai créées",
    vide: "Vous n'avez encore créé aucune page.",
    dates: [
      { champ: 'date_creation', entete: 'Créée le' },
      { champ: 'date_modification', entete: 'Modifiée le' }
    ]
  },
  {
    cle: 'modifiees',
    icone: 'pi pi-pencil',
    titre: "Pages que j'ai modifiées",
    note: `Seules les cinq dernières versions de chaque page sont conservées :
      une modification plus ancienne n'apparaît pas ici.`,
    vide: 'Aucune page modifiée.',
    dates: [
      { champ: 'date_ma_modification', entete: 'Ma dernière modification' },
      { champ: 'date_modification', entete: 'Dernière modification' }
    ]
  }
]

const pages = ref({ creees: [], modifiees: [] })
const onglets = computed(() => LISTES.map((liste) => ({
  ...liste, valeur: liste.cle, libelle: liste.titre, nombre: pages.value[liste.cle].length
})))
const { etat, charge } = useChargement()

onMounted(() => charge(async () => {
  pages.value = (await api.get('/pages/mes-pages')).data
}))
</script>

<template>
  <section class="carte">
    <h1>Mes pages</h1>

    <EtatChargement :etat="etat" erreur="La liste n'a pas pu être chargée. Réessayez dans un instant.">
      <p class="discret">
        Une page <Tag severity="warn" icon="pi pi-link" value="orpheline" /> n'est accessible
        par aucun lien de l'intranet : ni depuis une autre page, ni depuis une brève, ni depuis le menu
        (la liste des dernières mises à jour ne compte pas).
      </p>

      <Onglets :onglets="onglets">
        <template #default="{ onglet: liste }">
          <p v-if="liste.note" class="discret note">{{ liste.note }}</p>
          <Message v-if="!pages[liste.cle].length" severity="info" :closable="false">
            {{ liste.vide }}
          </Message>
          <DataTable
            v-else :value="pages[liste.cle]" data-key="id"
            :sort-field="liste.dates[0].champ" :sort-order="-1" striped-rows
          >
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
            <Column v-for="date in liste.dates" :key="date.champ" :field="date.champ" :header="date.entete" sortable>
              <template #body="{ data }">{{ formatJour(data[date.champ]) }}</template>
            </Column>
            <Column header="" class="print-hidden">
              <template #body="{ data }"><BoutonModifierPage :slug="data.slug" /></template>
            </Column>
          </DataTable>
        </template>
      </Onglets>
    </EtatChargement>
  </section>
</template>

<style scoped>
.note {
  margin-top: 0;
}

.orpheline {
  margin-left: 0.5rem;
  vertical-align: middle;
}
</style>
