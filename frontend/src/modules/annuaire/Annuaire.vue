<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import api from '@/core/api'
import { parametres } from './annuaire'
import ChampAnnuaire from './ChampAnnuaire.vue'
import ListeResultats from './ListeResultats.vue'

// Annuaire (données de tizoutis) : les entités choisies comme critères, et celles
// qui leur sont communes (par exemple les membres d'un groupe, ou de deux groupes à la fois).
// Les critères sont dans l'adresse (?s=12&s=34).
const props = defineProps({
  s: { type: Array, default: () => [] }
})

const router = useRouter()

const criteres = ref([])
const resultats = ref({ recherche: [], liste: [] })
// 'charge' | 'ok' | 'erreur'
const etat = ref('ok')

const ids = computed(() => props.s.map(Number).filter(Boolean))
const titreListe = computed(() => ids.value.length > 1 ? 'Éléments communs aux critères' : 'Éléments liés')

function recherche (nouveaux) {
  router.push({ name: 'annuaire', query: nouveaux.length ? { s: nouveaux } : {} })
}

function ajoute (entite) {
  if (!ids.value.includes(entite.id)) recherche([...ids.value, entite.id])
}

function retire (id) {
  recherche(ids.value.filter((x) => x !== id))
}

watch(ids, async (liste) => {
  if (!liste.length) {
    criteres.value = []
    resultats.value = { recherche: [], liste: [] }
    etat.value = 'ok'
    return
  }
  etat.value = 'charge'
  try {
    const p = parametres(liste)
    const [lib, res] = await Promise.all([
      api.get('/annuaire/lib_entites', { params: p }),
      api.get('/annuaire/entites', { params: p })
    ])
    // dans l'ordre où on les a choisis
    criteres.value = liste.map((id) => lib.data.find((e) => e.id === id)).filter(Boolean)
    resultats.value = res.data
    etat.value = 'ok'
  } catch (err) {
    etat.value = 'erreur'
  }
}, { immediate: true })
</script>

<template>
  <div class="annuaire">
    <section class="carte recherche">
      <h1><i class="pi pi-address-book" aria-hidden="true" /> Annuaire</h1>
      <ul v-if="criteres.length" class="criteres">
        <li v-for="c in criteres" :key="c.id">
          <span><strong>{{ c.label }}</strong> <small v-if="c.fonction">{{ c.fonction }}</small></span>
          <Button v-tooltip.top="'Retirer ce critère'" icon="pi pi-times" text rounded size="small" severity="secondary" aria-label="Retirer ce critère" @click="retire(c.id)" />
        </li>
      </ul>
      <ChampAnnuaire
        :placeholder="criteres.length ? 'Ajouter un critère…' : 'Chercher un contact, un groupe…'"
        @choisi="ajoute"
      />
      <p class="discret aide">
        Choisissez un groupe pour en voir les membres ; plusieurs critères donnent les éléments communs à tous.
        Les fiches se modifient dans tizoutis.
      </p>
    </section>

    <div v-if="etat === 'charge'" class="chargement">
      <ProgressSpinner aria-label="Recherche en cours" />
    </div>
    <Message v-else-if="etat === 'erreur'" severity="error" :closable="false">
      L'annuaire n'a pas répondu. Réessayez dans un instant.
    </Message>
    <div v-else-if="ids.length" class="colonnes">
      <ListeResultats class="carte" titre="Éléments recherchés" :entites="resultats.recherche" />
      <ListeResultats class="carte" :titre="titreListe" :entites="resultats.liste" :criteres="ids" outils />
    </div>
  </div>
</template>

<style scoped>
.annuaire {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

h1 i {
  color: var(--orange-pnc);
}

.criteres {
  margin: 0 0 0.6rem;
  padding: 0;
  list-style: none;
}

.criteres li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.3rem;
  padding: 0.2rem 0.2rem 0.2rem 0.8rem;
  border-radius: 8px;
  background-color: var(--p-primary-50);
}

.criteres small {
  color: var(--p-text-muted-color);
}

.aide {
  margin-bottom: 0;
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

@media (max-width: 900px) {
  .colonnes {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
