<script setup>
import { ref, watch } from 'vue'

import api from '@/core/api'
import { useAuthStore } from '@/store/auth'
import ContenuMd from '@/components/ContenuMd.vue'
import { NIVEAUX as LISTE_NIVEAUX, TITRE_DEFAUT } from './capsules'

const auth = useAuthStore()

// capsule du jour de l'utilisateur connecté (null : aucune à montrer)
const capsule = ref(null)

const NIVEAUX = LISTE_NIVEAUX.map(({ valeur }) => valeur)

// toutes les capsules visibles et le nombre de passages de chaque niveau,
// chargés au premier clic sur une flèche
const toutes = ref(null)
const cycles = ref({})
// capsule affichée (capsule du jour ou celle feuilletée) et son passage
const courante = ref(null)
const cycle = ref(1)

// niveaux parcourus (ni désactivés ni vides)
function niveauxActifs () {
  return NIVEAUX.filter((n) => cycles.value[n] !== 0 && toutes.value.some((c) => c.niveau === n))
}

// capsule voisine dans le parcours de l'utilisateur : les capsules d'un
// niveau se parcourent autant de fois que le niveau le prévoit avant de passer
// au niveau suivant. null : pas de voisine (début du parcours)
function voisine (sens) {
  const niveau = courante.value.niveau
  const liste = toutes.value.filter((c) => c.niveau === niveau)
  const rang = liste.findIndex((c) => c.id === courante.value.id)
  const autres = niveauxActifs()
  const maximum = cycles.value[niveau]
  if (sens === 1) {
    if (rang + 1 < liste.length) return { capsule: liste[rang + 1], cycle: cycle.value }
    if (maximum === -1 || cycle.value < maximum) return { capsule: liste[0], cycle: cycle.value + 1 }
    const suivant = autres.find((n) => NIVEAUX.indexOf(n) > NIVEAUX.indexOf(niveau))
    const cible = suivant || autres[0]
    return { capsule: toutes.value.find((c) => c.niveau === cible), cycle: 1 }
  }
  if (rang > 0) return { capsule: liste[rang - 1], cycle: cycle.value }
  if (cycle.value > 1) return { capsule: liste[liste.length - 1], cycle: cycle.value - 1 }
  const precedent = autres.filter((n) => NIVEAUX.indexOf(n) < NIVEAUX.indexOf(niveau)).pop()
  if (!precedent) return null
  const celles = toutes.value.filter((c) => c.niveau === precedent)
  const passages = cycles.value[precedent]
  return { capsule: celles[celles.length - 1], cycle: passages === -1 ? 1 : passages }
}

async function feuillete (sens) {
  try {
    if (toutes.value === null) {
      const { data } = await api.get('/capsules/visibles')
      cycles.value = data.cycles
      toutes.value = data.capsules
    }
  } catch (err) {
    return
  }
  if (toutes.value.length < 2) return
  const cible = voisine(sens)
  if (!cible || !cible.capsule) return
  courante.value = cible.capsule
  cycle.value = cible.cycle
  // le serveur ne fait avancer le suivi que si cette capsule est plus loin
  api.post(`/capsules/${cible.capsule.id}/vue`, { cycle: cible.cycle }).catch(() => {})
}

// le serveur choisit la capsule et note qu'elle a été vue
watch(() => auth.estConnecte, async (connecte) => {
  capsule.value = courante.value = toutes.value = null
  if (!connecte) return
  try {
    const { data } = await api.get('/capsules/du-jour')
    capsule.value = courante.value = data.capsule
    // une capsule « nouvelle » d'un autre niveau que le suivi se lit au passage 1
    cycle.value = data.capsule && data.capsule.niveau === data.niveau ? data.cycle : 1
  } catch (err) {
    capsule.value = courante.value = null
  }
}, { immediate: true })
</script>

<template>
  <aside v-if="capsule && courante" class="capsule carte print-hidden">
    <Button icon="pi pi-chevron-left" text rounded severity="secondary" aria-label="Capsule précédente"
            v-tooltip.top="'Capsule précédente'" @click="feuillete(-1)" />
    <div class="capsule-corps">
      <div class="capsule-entete">
        <h1><i class="pi pi-lightbulb" aria-hidden="true" /> {{ courante.titre || TITRE_DEFAUT }}</h1>
        <Tag v-if="courante.niveau === 'nouvel_arrivant'" value="Bienvenue !" rounded />
      </div>
      <ContenuMd class="capsule-texte" :html="courante.html" />
    </div>
    <Button icon="pi pi-chevron-right" text rounded severity="secondary" aria-label="Capsule suivante"
            v-tooltip.top="'Capsule suivante'" @click="feuillete(1)" />
  </aside>
</template>

<style scoped>
.capsule {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0 0 2.5rem;
  padding: 1.2rem 0.75rem;
  border: 1px solid var(--p-primary-200);
  background-color: var(--p-primary-50);
  box-shadow: 0 3px 10px rgba(15, 23, 42, 0.12);
}

.capsule-corps {
  flex: 1;
  min-width: 0;
}

.capsule-entete {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 0.6rem;
}

.capsule-entete .p-tag {
  flex-shrink: 0;
}

h1 {
  margin: 0;
  font-size: 1.3rem;
}

h1 .pi {
  font-size: 1.2rem;
}

.capsule-texte {
  font-size: 1.1rem;
}

.capsule-texte :deep(p:last-child) {
  margin-bottom: 0;
}
</style>
