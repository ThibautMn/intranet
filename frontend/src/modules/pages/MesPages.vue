<script setup>
import { computed, onMounted, ref } from 'vue'
import { useToast } from 'primevue/usetoast'

import api from '@/core/api'
import { useChargement } from '@/core/chargement'
import { useAuthStore } from '@/store/auth'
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
// un administrateur reçoit toutes les brèves, pas seulement les siennes
const auth = useAuthStore()
const breves = ref([])
const onglets = computed(() => [
  ...LISTES.map((liste) => ({
    ...liste, valeur: liste.cle, libelle: liste.titre, nombre: pages.value[liste.cle].length
  })),
  {
    valeur: 'breves',
    libelle: auth.estAdmin ? 'Toutes les brèves' : 'Mes brèves',
    icone: 'pi pi-megaphone',
    nombre: breves.value.length
  }
])
// onglet ouvert : le bouton de création en haut de l'encart en dépend
const ouvert = ref(LISTES[0].cle)
const { etat, charge } = useChargement()
const toast = useToast()
// brèves dont l'archivage est en cours d'enregistrement
const enCours = ref(new Set())

onMounted(() => charge(async () => {
  const [reponsePages, reponseBreves] = await Promise.all([
    api.get('/pages/mes-pages'), api.get('/breves/mes-breves')
  ])
  pages.value = reponsePages.data
  breves.value = reponseBreves.data
}))

// La case est déjà cochée ou décochée : elle revient en arrière si l'enregistrement échoue.
async function changeArchivage (breve) {
  enCours.value.add(breve.id)
  const adresse = `/breves/${breve.id}/archive`
  try {
    await (breve.archivee ? api.post(adresse) : api.delete(adresse))
  } catch {
    breve.archivee = !breve.archivee
    toast.add({
      severity: 'error',
      summary: breve.archivee ? 'Désarchivage impossible' : 'Archivage impossible',
      detail: 'La brève n\'a pas pu être modifiée. Réessayez dans un instant.',
      life: 5000
    })
  } finally {
    enCours.value.delete(breve.id)
  }
}
</script>

<template>
  <section class="carte">
    <div class="entete">
      <h1>Mes pages</h1>
      <Button
        v-if="ouvert === 'breves'" as="router-link" class="print-hidden"
        icon="pi pi-plus" label="Créer une brève" size="small" :to="{ name: 'edition-breve' }"
      />
      <Button
        v-else as="router-link" class="print-hidden"
        icon="pi pi-plus" label="Créer une page" size="small" :to="{ name: 'edition-page' }"
      />
    </div>

    <EtatChargement :etat="etat" erreur="La liste n'a pas pu être chargée. Réessayez dans un instant.">
      <Onglets v-model="ouvert" :onglets="onglets">
        <template #default="{ onglet: liste }">
          <template v-if="liste.valeur === 'breves'">
            <p class="discret note">
              Une brève archivée n'est plus affichée nulle part sur l'intranet, mais elle est conservée :
              décochez la case pour la publier de nouveau.
            </p>
            <Message v-if="!breves.length" severity="info" :closable="false">
              Vous n'avez encore publié aucune brève.
            </Message>
            <DataTable
              v-else :value="breves" data-key="id"
              sort-field="date_publication" :sort-order="-1" striped-rows
              paginator :rows="30"
            >
              <Column field="titre" header="Brève" sortable>
                <template #body="{ data }">
                  <span :class="{ archivee: data.archivee, discret: !data.titre }">{{ data.titre || '(sans titre)' }}</span>
                </template>
              </Column>
              <Column v-if="auth.estAdmin" field="auteur" header="Auteur" sortable />
              <Column field="date_publication" header="Publiée le" sortable>
                <template #body="{ data }">{{ formatJour(data.date_publication) }}</template>
              </Column>
              <Column field="archivee" header="Archivée" sortable>
                <template #body="{ data }">
                  <Checkbox
                    v-model="data.archivee" binary :input-id="`archivee-${data.id}`"
                    :disabled="enCours.has(data.id)"
                    :aria-label="data.archivee ? 'Désarchiver cette brève' : 'Archiver cette brève'"
                    @update:model-value="changeArchivage(data)"
                  />
                </template>
              </Column>
              <Column header="" class="print-hidden">
                <template #body="{ data }">
                  <Button
                    v-if="!data.archivee" as="router-link"
                    v-tooltip.left="'Modifier cette brève'" text rounded icon="pi pi-pencil"
                    aria-label="Modifier cette brève"
                    :to="{ name: 'edition-breve', params: { id: data.id } }"
                  />
                </template>
              </Column>
            </DataTable>
          </template>
          <template v-else>
            <p class="discret">
              Une page <Tag severity="warn" icon="pi pi-link" value="orpheline" /> n'est accessible
              par aucun lien de l'intranet : ni depuis une autre page, ni depuis une brève, ni depuis le menu
              (la liste des dernières mises à jour ne compte pas).
            </p>
            <p v-if="liste.note" class="discret note">{{ liste.note }}</p>
            <Message v-if="!pages[liste.cle].length" severity="info" :closable="false">
              {{ liste.vide }}
            </Message>
            <DataTable
              v-else :value="pages[liste.cle]" data-key="id"
              :sort-field="liste.dates[0].champ" :sort-order="-1" striped-rows
              paginator :rows="30"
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
        </template>
      </Onglets>
    </EtatChargement>
  </section>
</template>

<style scoped>
/* titre à gauche, bouton de création à droite */
.entete {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
  align-items: center;
  justify-content: space-between;
}

.note {
  margin-top: 0;
}

.archivee {
  color: var(--p-text-muted-color);
  text-decoration: line-through;
}

.orpheline {
  margin-left: 0.5rem;
  vertical-align: middle;
}
</style>
