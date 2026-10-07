<script setup>
// Éditeur d'une liste d'éléments de menu. Un groupe contient des colonnes,
// chacune étant à son tour une liste d'éléments : le composant est récursif.
const elements = defineModel({ type: Array, required: true })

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
  if (groupe.columns[index].length && !window.confirm('Supprimer cette colonne et tout son contenu ?')) return
  groupe.columns.splice(index, 1)
}
</script>

<template>
  <ul class="colonne">
    <li v-for="(element, index) in elements" :key="index" :class="element.type">
      <div class="ligne">
        <span class="genre">{{ element.type === 'link' ? 'Lien' : 'Groupe' }}</span>
        <input v-model="element.label" type="text" placeholder="Libellé" aria-label="Libellé">
        <template v-if="element.type === 'link'">
          <input v-model="element.target" type="text" placeholder="Adresse (/page ou https://…)" aria-label="Adresse">
          <label class="onglet"><input v-model="element.open_ext" type="checkbox"> nouvel onglet</label>
        </template>
        <span class="boutons">
          <button type="button" class="bouton petit" title="Monter" :disabled="index === 0" @click="deplace(index, -1)">↑</button>
          <button type="button" class="bouton petit" title="Descendre" :disabled="index === elements.length - 1" @click="deplace(index, 1)">↓</button>
          <button type="button" class="bouton petit danger" @click="retire(index)">Supprimer</button>
        </span>
      </div>

      <details v-if="element.type === 'group'">
        <summary>{{ element.columns.length }} colonne(s)</summary>
        <div v-for="(colonne, j) in element.columns" :key="j" class="sous-colonne">
          <div class="titre-colonne">
            Colonne {{ j + 1 }}
            <button type="button" class="bouton petit danger" @click="retireColonne(element, j)">Supprimer la colonne</button>
          </div>
          <MenuColonne v-model="element.columns[j]" />
        </div>
        <button type="button" class="bouton petit" @click="element.columns.push([])">Ajouter une colonne</button>
      </details>
    </li>
    <li class="ajouts">
      <button type="button" class="bouton petit" @click="ajouteLien">Ajouter un lien</button>
      <button type="button" class="bouton petit" @click="ajouteGroupe">Ajouter un groupe</button>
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
  margin: 0.5em 0;
  padding: 0.5em;
  border: 2px solid #ccc;
}

.colonne > li.group {
  background-color: #eee;
}

.colonne > li.ajouts {
  border: 0;
  padding-left: 0;
}

.ligne {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5em;
  align-items: center;
}

.ligne input[type="text"] {
  flex: 1 1 12em;
  width: auto;
}

.genre {
  width: 4em;
  font-weight: bold;
}

.onglet {
  font-weight: normal;
  white-space: nowrap;
}

.boutons {
  display: flex;
  gap: 0.3em;
}

details {
  margin-top: 0.5em;
}

summary {
  cursor: pointer;
}

.sous-colonne {
  margin: 0.5em 0 0.5em 1em;
  padding: 0.5em 0.5em 0.5em 1em;
  background-color: #fff;
  border-left: 4px solid var(--orange-pnc);
}

.titre-colonne {
  display: flex;
  justify-content: space-between;
  font-weight: bold;
}

.ajouts .bouton + .bouton {
  margin-left: 0.4em;
}
</style>
