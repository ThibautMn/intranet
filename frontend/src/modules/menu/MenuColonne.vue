<script setup>
import { ref } from 'vue'
import { useConfirm } from 'primevue/useconfirm'

import ChoixIcone from './ChoixIcone.vue'

// Éditeur d'une liste d'éléments de menu. Un groupe contient des colonnes,
// chacune étant à son tour une liste d'éléments : le composant est récursif.
const elements = defineModel({ type: Array, required: true })

const confirm = useConfirm()

// liens dont les champs icône / description sont dépliés
const details = ref(new Set())

function basculeDetails (element) {
  if (details.value.has(element)) details.value.delete(element)
  else details.value.add(element)
}

function detailsVisibles (element) {
  return details.value.has(element) || Boolean(element.icone || element.description || element.notice)
}

function ajouteLien () {
  elements.value.push({ type: 'link', label: '', target: '', open_ext: false })
}

function ajouteGroupe () {
  elements.value.push({ type: 'group', label: '', columns: [[]] })
}

function retire (index) {
  elements.value.splice(index, 1)
}

function deplace (index, sens) {
  const cible = index + sens
  if (cible < 0 || cible >= elements.value.length) return
  const [element] = elements.value.splice(index, 1)
  elements.value.splice(cible, 0, element)
}

function retireColonne (groupe, index) {
  const colonne = groupe.columns[index]
  const retireLa = () => groupe.columns.splice(groupe.columns.indexOf(colonne), 1)
  if (!colonne.length) {
    retireLa()
    return
  }
  confirm.require({
    header: 'Supprimer la colonne',
    message: 'Supprimer cette colonne et tout son contenu ?',
    icon: 'pi pi-exclamation-triangle',
    acceptProps: { label: 'Supprimer', severity: 'danger' },
    rejectProps: { label: 'Annuler', severity: 'secondary', text: true },
    accept: retireLa
  })
}
</script>

<template>
  <ul class="colonne">
    <li v-for="(element, index) in elements" :key="index" :class="element.type">
      <div class="ligne">
        <i class="genre" :class="element.type === 'link' ? 'pi pi-link' : 'pi pi-folder'" :title="element.type === 'link' ? 'Lien' : 'Groupe'" />
        <InputText v-model="element.label" size="small" placeholder="Libellé" aria-label="Libellé" />
        <template v-if="element.type === 'link'">
          <InputText v-model="element.target" size="small" placeholder="Adresse (/page ou https://…)" aria-label="Adresse" />
          <label class="onglet"><Checkbox v-model="element.open_ext" binary /> nouvel onglet</label>
          <Button
            v-tooltip.top="'Icône, description et notice (bandes de l\'accueil)'"
            icon="pi pi-image" severity="secondary" text rounded size="small"
            aria-label="Icône et description"
            :aria-expanded="detailsVisibles(element)"
            @click="basculeDetails(element)"
          />
        </template>
        <span class="boutons">
          <Button v-tooltip.top="'Monter'" icon="pi pi-arrow-up" severity="secondary" text rounded size="small" aria-label="Monter" :disabled="index === 0" @click="deplace(index, -1)" />
          <Button v-tooltip.top="'Descendre'" icon="pi pi-arrow-down" severity="secondary" text rounded size="small" aria-label="Descendre" :disabled="index === elements.length - 1" @click="deplace(index, 1)" />
          <Button v-tooltip.top="'Supprimer'" icon="pi pi-trash" severity="danger" text rounded size="small" aria-label="Supprimer" @click="retire(index)" />
        </span>
      </div>

      <div v-if="element.type === 'link' && detailsVisibles(element)" class="ligne details-lien">
        <ChoixIcone v-model="element.icone" />
        <InputText v-model="element.description" size="small" maxlength="300" placeholder="Description courte (deux lignes au plus)" aria-label="Description" />
        <InputText v-model="element.notice" size="small" placeholder="Adresse de la notice (facultatif)" aria-label="Adresse de la notice" />
      </div>

      <details v-if="element.type === 'group'">
        <summary>{{ element.columns.length }} colonne(s)</summary>
        <div v-for="(colonne, j) in element.columns" :key="j" class="sous-colonne">
          <div class="titre-colonne">
            Colonne {{ j + 1 }}
            <Button label="Supprimer la colonne" icon="pi pi-trash" severity="danger" text size="small" @click="retireColonne(element, j)" />
          </div>
          <MenuColonne v-model="element.columns[j]" />
        </div>
        <Button label="Ajouter une colonne" icon="pi pi-plus" severity="secondary" outlined size="small" @click="element.columns.push([])" />
      </details>
    </li>
    <li class="ajouts">
      <Button label="Ajouter un lien" icon="pi pi-link" severity="secondary" outlined size="small" @click="ajouteLien" />
      <Button label="Ajouter un groupe" icon="pi pi-folder" severity="secondary" outlined size="small" @click="ajouteGroupe" />
    </li>
  </ul>
</template>

<style scoped>
.colonne {
  margin: 0;
  padding: 0;
  list-style: none;
}

.colonne > li {
  margin: 0.5rem 0;
  padding: 0.4rem 0.7rem;
  border: 1px solid var(--p-content-border-color);
  border-radius: 8px;
  background-color: var(--p-content-background);
}

.colonne > li.group {
  background-color: var(--p-surface-50);
}

.colonne > li.ajouts {
  display: flex;
  gap: 0.5rem;
  padding: 0;
  border: 0;
  background: none;
}

.ligne {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

.ligne :deep(.p-inputtext) {
  flex: 1 1 12rem;
}

.details-lien {
  margin: 0.4rem 0 0.1rem 2rem;
}

.genre {
  width: 1.5rem;
  color: var(--p-text-muted-color);
  text-align: center;
}

.group > .ligne > .genre {
  color: var(--orange-pnc);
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

details {
  margin: 0.4rem 0;
}

summary {
  color: var(--p-text-muted-color);
  cursor: pointer;
}

.sous-colonne {
  margin: 0.5rem 0 0.8rem 0.5rem;
  padding-left: 1rem;
  border-left: 3px solid var(--orange-pnc);
}

.titre-colonne {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
}
</style>
