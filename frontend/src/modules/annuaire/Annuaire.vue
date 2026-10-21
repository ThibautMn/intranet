<script setup>
import { computed, ref, watch } from 'vue'

import api from '@/core/api'
import { useChargement } from '@/core/chargement'
import AvecOutils from '@/components/AvecOutils.vue'
import EtatChargement from '@/components/EtatChargement.vue'
import { idsCriteres, parametres } from './annuaire'
import ListeResultats from './ListeResultats.vue'

// Résultats de l'annuaire (données de tizoutis) : les entités choisies comme critères
// dans l'encart de la colonne d'outils, et celles qui leur sont communes (par exemple
// les membres d'un groupe, ou de deux groupes à la fois). Critères dans l'adresse (?s=12&s=34).
const props = defineProps({
  s: { type: [String, Array], default: () => [] }
})

const resultats = ref({ recherche: [], liste: [] })
const { etat, charge } = useChargement('ok')

const ids = computed(() => idsCriteres(props.s))
const titreListe = computed(() => ids.value.length > 1 ? 'Éléments communs aux critères' : 'Éléments liés')

watch(ids, (liste) => {
  if (!liste.length) {
    resultats.value = { recherche: [], liste: [] }
    etat.value = 'ok'
    return
  }
  charge(async () => {
    resultats.value = (await api.get('/annuaire/entites', { params: parametres(liste) })).data
  })
}, { immediate: true })
</script>

<template>
  <AvecOutils :sans-applications="ids.length > 0">
    <EtatChargement
      :etat="etat"
      erreur="L'annuaire n'a pas répondu. Réessayez dans un instant."
      libelle="Recherche en cours"
    >
      <section v-if="!ids.length" class="carte">
        <h1><i class="pi pi-address-book" aria-hidden="true" /> Annuaire</h1>
        <p>
          Cherchez un contact, une entreprise, une commune ou un groupe dans l'encart Annuaire.
          Choisir un groupe affiche ses membres ; avec plusieurs critères, on obtient les éléments communs à tous.
        </p>
        <p class="discret">Les fiches se modifient dans tizoutis.</p>
      </section>
      <div v-else class="colonnes">
        <ListeResultats class="carte" titre="Éléments recherchés" :entites="resultats.recherche" />
        <ListeResultats class="carte" :titre="titreListe" :entites="resultats.liste" :criteres="ids" outils />
      </div>
    </EtatChargement>
  </AvecOutils>
</template>

<style scoped>
.colonnes {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 2fr);
  gap: 1.5rem;
  align-items: start;
}

@media (max-width: 1350px) {
  .colonnes {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
