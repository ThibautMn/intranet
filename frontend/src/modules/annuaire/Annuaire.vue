<script setup>
import { computed, ref, watch } from 'vue'

import api from '@/core/api'
import AvecOutils from '@/components/AvecOutils.vue'
import { idsCriteres, parametres } from './annuaire'
import ListeResultats from './ListeResultats.vue'

// Résultats de l'annuaire (données de tizoutis) : les entités choisies comme critères
// dans l'encart de la colonne d'outils, et celles qui leur sont communes (par exemple
// les membres d'un groupe, ou de deux groupes à la fois). Critères dans l'adresse (?s=12&s=34).
const props = defineProps({
  s: { type: [String, Array], default: () => [] }
})

const resultats = ref({ recherche: [], liste: [] })
// 'charge' | 'ok' | 'erreur'
const etat = ref('ok')

const ids = computed(() => idsCriteres(props.s))
const titreListe = computed(() => ids.value.length > 1 ? 'Éléments communs aux critères' : 'Éléments liés')

watch(ids, async (liste) => {
  if (!liste.length) {
    resultats.value = { recherche: [], liste: [] }
    etat.value = 'ok'
    return
  }
  etat.value = 'charge'
  try {
    resultats.value = (await api.get('/annuaire/entites', { params: parametres(liste) })).data
    etat.value = 'ok'
  } catch (err) {
    etat.value = 'erreur'
  }
}, { immediate: true })
</script>

<template>
  <AvecOutils>
    <div v-if="etat === 'charge'" class="chargement">
      <ProgressSpinner aria-label="Recherche en cours" />
    </div>
    <Message v-else-if="etat === 'erreur'" severity="error" :closable="false">
      L'annuaire n'a pas répondu. Réessayez dans un instant.
    </Message>
    <section v-else-if="!ids.length" class="carte">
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
  </AvecOutils>
</template>

<style scoped>
h1 i {
  color: var(--orange-pnc);
}

.chargement {
  display: flex;
  justify-content: center;
}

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
