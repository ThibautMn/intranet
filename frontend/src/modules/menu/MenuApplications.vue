<script setup>
import ToggleSwitch from 'primevue/toggleswitch'

import { copieProfonde, deplaceDans } from '@/core/listes'
import { nouveauLien } from '@/store/menu'
import BoutonsOrdre from '@/components/BoutonsOrdre.vue'
import VignetteApplication from '@/components/VignetteApplication.vue'
import CaseNouvelOnglet from './CaseNouvelOnglet.vue'
import ChampsBandeLien from './ChampsBandeLien.vue'

// Éditeur des liens d'une bande de l'accueil (« Applications personnelles ») ou des applications par défaut.
// v-model = la liste des liens, modifiée sur place ; `nouveau` : champs en plus d'un
// lien ajouté ; `desactivable` : interrupteur « active » par lien (un lien désactivé,
// `desactive: true`, reste enregistré mais n'est plus affiché dans la bande) ;
// `supprimable` : faux, seuls les liens ajoutés depuis l'ouverture de l'éditeur (pas
// encore enregistrés) peuvent être supprimés, les autres seulement désactivés. Le slot
// `supplement` (reçoit `lien`) ajoute des champs à chaque lien.
const liens = defineModel({ type: Array, required: true })
const props = defineProps({
  nouveau: { type: Object, default: () => ({}) },
  desactivable: { type: Boolean, default: true },
  supprimable: { type: Boolean, default: true }
})

// liens ajoutés ici, toujours supprimables (le parent en refait des copies à
// l'enregistrement : ils sortent alors de la liste)
const ajoutes = new WeakSet()

function supprimable (lien) {
  return props.supprimable || ajoutes.has(lien)
}

function active (lien, valeur) {
  lien.desactive = !valeur
}

function ajoute () {
  liens.value.push(nouveauLien({ open_ext: true, ...copieProfonde(props.nouveau) }))
  ajoutes.add(liens.value[liens.value.length - 1])
}
</script>

<template>
  <ul>
    <li v-for="(lien, index) in liens" :key="index" class="application" :class="{ desactivee: lien.desactive }">
      <VignetteApplication :icone="lien.icone" />
      <div class="champs">
        <InputText v-model="lien.label" size="small" placeholder="Nom de l'application" aria-label="Nom de l'application" />
        <InputText v-model="lien.target" size="small" placeholder="Adresse (https://… ou /page)" aria-label="Adresse" />
        <CaseNouvelOnglet v-model="lien.open_ext" />
        <ChampsBandeLien v-model:icone="lien.icone" v-model:description="lien.description" v-model:notice="lien.notice" />
        <slot name="supplement" :lien="lien" />
      </div>
      <label v-if="desactivable" class="active" v-tooltip.top="lien.desactive ? 'Invisible : enregistrée mais masquée de la bande' : 'Affichée dans la bande'">
        <ToggleSwitch :model-value="!lien.desactive" @update:model-value="active(lien, $event)" />
        {{ lien.desactive ? 'invisible' : 'visible' }}
      </label>
      <BoutonsOrdre
        :premier="index === 0" :dernier="index === liens.length - 1"
        :on-supprimer="supprimable(lien) ? () => liens.splice(index, 1) : undefined"
        @monter="deplaceDans(liens, index, -1)" @descendre="deplaceDans(liens, index, 1)"
      />
    </li>
  </ul>
  <Button label="Ajouter une application" icon="pi pi-plus" severity="secondary" outlined size="small" @click="ajoute" />
</template>

<style scoped>
ul {
  margin: 0 0 0.6rem;
  padding: 0;
  list-style: none;
}

.application {
  display: flex;
  gap: 0.8rem;
  align-items: center;
  margin: 0.5rem 0;
  padding: 0.6rem 0.7rem;
  border: 1px solid var(--p-content-border-color);
  border-radius: 8px;
  background-color: var(--p-content-background);
}

/* reste modifiable, mais se distingue des applications affichées */
.desactivee {
  border-style: dashed;
  background-color: var(--p-surface-50);
}

.desactivee > .vignette,
.desactivee > .champs {
  opacity: 0.55;
}

.active {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  align-items: center;
  width: 5.5rem;
  color: var(--p-text-muted-color);
  font-size: 0.8rem;
}

.champs {
  display: flex;
  flex: 1;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
  min-width: 0;
}

.champs > :deep(.p-inputtext) {
  flex: 1 1 12rem;
}

.champs > :deep(.description) {
  flex-basis: 20rem;
}

.champs > :deep(.notice) {
  flex-basis: 16rem;
}

.champs > :deep(.groupes) {
  flex: 1 1 20rem;
}

@media (max-width: 900px) {
  .application {
    flex-wrap: wrap;
  }
  .application > .vignette {
    display: none;
  }
}
</style>
