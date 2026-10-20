<script setup>
import { computed } from 'vue'
import { PrimeIcons } from '@primevue/core/api'
import iconesTabler from 'virtual:icones-tabler'

// Choix d'une icône PrimeIcons ou Tabler, toutes au trait pour rester homogènes
// (les quelques PrimeIcons pleines « -fill » sont écartées) ; v-model = classe CSS
// ('pi pi-xxx' ou 'ti ti-xxx'), null si aucune
const icone = defineModel({ type: String, default: null })

const JEUX = { pi: 'PrimeIcons', ti: 'Tabler' }

const icones = [
  ...Object.values(PrimeIcons)
    .filter((classe) => !classe.endsWith('-fill'))
    .sort()
    .map((classe) => ({ classe, nom: classe.slice(6), termes: classe.slice(6) })),
  ...iconesTabler
].map((i) => ({ ...i, jeu: JEUX[i.classe.split(' ')[0]] }))

const parClasse = new Map(icones.map((i) => [i.classe, i]))

// une classe inconnue (icône retirée d'une version) reste affichée telle quelle
const choisie = computed(() => icone.value && (parClasse.get(icone.value) || { classe: icone.value, nom: icone.value }))
</script>

<template>
  <Select
    v-model="icone"
    :options="icones"
    option-label="nom"
    option-value="classe"
    filter
    :filter-fields="['termes']"
    filter-placeholder="Nom (en anglais)"
    show-clear
    :virtual-scroller-options="{ itemSize: 36 }"
    size="small"
    placeholder="Icône"
    aria-label="Icône"
    class="choix-icone"
  >
    <template #value="{ placeholder }">
      <span v-if="choisie" class="option-icone"><i :class="choisie.classe" aria-hidden="true" /> {{ choisie.nom }}</span>
      <span v-else>{{ placeholder }}</span>
    </template>
    <template #option="{ option }">
      <span class="option-icone">
        <i :class="option.classe" aria-hidden="true" />
        <span class="nom">{{ option.nom }}</span>
        <small class="jeu">{{ option.jeu }}</small>
      </span>
    </template>
  </Select>
</template>

<style scoped>
.choix-icone {
  width: 13rem;
}

.option-icone {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  width: 100%;
}

.option-icone i {
  width: 1.25rem;
  text-align: center;
}

.option-icone .nom {
  flex: 1;
}

.option-icone .jeu {
  color: var(--p-text-muted-color);
}
</style>
