<script setup>
import ChoixIcone from './ChoixIcone.vue'

// Éditeur des liens du groupe « Applications internes » (bande de l'accueil).
// v-model = les colonnes du groupe, modifiées sur place : le menu complet
// affiché plus bas reflète les mêmes changements.
const colonnes = defineModel({ type: Array, required: true })

function ajoute (colonne) {
  colonne.push({ type: 'link', label: '', target: '', open_ext: true, icone: null, description: '', notice: '' })
}

function retire (colonne, index) {
  colonne.splice(index, 1)
}

// déplace d'un cran ; aux extrémités d'une colonne, passe à la colonne voisine
function deplace (j, index, sens) {
  const colonne = colonnes.value[j]
  const cible = index + sens
  if (cible >= 0 && cible < colonne.length) {
    const [lien] = colonne.splice(index, 1)
    colonne.splice(cible, 0, lien)
    return
  }
  const voisine = colonnes.value[j + sens]
  if (!voisine) return
  const [lien] = colonne.splice(index, 1)
  if (sens < 0) voisine.push(lien)
  else voisine.unshift(lien)
}

function premier (j, index) {
  return j === 0 && index === 0
}

function dernier (j, index) {
  return j === colonnes.value.length - 1 && index === colonnes.value[j].length - 1
}
</script>

<template>
  <div v-for="(colonne, j) in colonnes" :key="j" class="colonne">
    <h3 v-if="colonnes.length > 1">Colonne {{ j + 1 }} du menu</h3>
    <ul>
      <template v-for="(lien, index) in colonne" :key="index">
        <li v-if="lien.type === 'link'" class="application">
          <span class="icone"><i :class="lien.icone || 'pi pi-external-link'" aria-hidden="true" /></span>
          <div class="champs">
            <InputText v-model="lien.label" size="small" placeholder="Nom de l'application" aria-label="Nom de l'application" />
            <InputText v-model="lien.target" size="small" placeholder="Adresse (https://… ou /page)" aria-label="Adresse" />
            <label class="onglet"><Checkbox v-model="lien.open_ext" binary /> nouvel onglet</label>
            <ChoixIcone v-model="lien.icone" />
            <InputText
              v-model="lien.description"
              class="description"
              size="small"
              maxlength="300"
              placeholder="Description courte (deux lignes au plus)"
              aria-label="Description"
            />
            <InputText
              v-model="lien.notice"
              class="notice"
              size="small"
              placeholder="Adresse de la notice (facultatif)"
              aria-label="Adresse de la notice"
            />
          </div>
          <span class="boutons">
            <Button v-tooltip.top="'Monter'" icon="pi pi-arrow-up" severity="secondary" text rounded size="small" aria-label="Monter" :disabled="premier(j, index)" @click="deplace(j, index, -1)" />
            <Button v-tooltip.top="'Descendre'" icon="pi pi-arrow-down" severity="secondary" text rounded size="small" aria-label="Descendre" :disabled="dernier(j, index)" @click="deplace(j, index, 1)" />
            <Button v-tooltip.top="'Supprimer'" icon="pi pi-trash" severity="danger" text rounded size="small" aria-label="Supprimer" @click="retire(colonne, index)" />
          </span>
        </li>
      </template>
    </ul>
    <Button label="Ajouter une application" icon="pi pi-plus" severity="secondary" outlined size="small" @click="ajoute(colonne)" />
  </div>
</template>

<style scoped>
.colonne + .colonne {
  margin-top: 1.2rem;
}

h3 {
  margin: 0 0 0.4rem;
  color: var(--p-text-muted-color);
  font-size: 0.95rem;
}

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

.icone {
  display: flex;
  flex: 0 0 3rem;
  align-items: center;
  justify-content: center;
  height: 3rem;
  border-radius: 10px;
  background-color: var(--p-primary-50);
  color: var(--p-primary-600);
}

.icone i {
  font-size: 1.5rem;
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

.champs > .description {
  flex-basis: 20rem;
}

.champs > .notice {
  flex-basis: 16rem;
}

.onglet {
  display: flex;
  gap: 0.4rem;
  align-items: center;
  white-space: nowrap;
}

.boutons {
  display: flex;
}

@media (max-width: 900px) {
  .application {
    flex-wrap: wrap;
  }
  .icone {
    display: none;
  }
}
</style>
