<script setup>
import { onMounted, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/store/auth'
import { useMenuStore } from '@/store/menu'

const auth = useAuthStore()
const menuStore = useMenuStore()
const router = useRouter()

// éléments de premier niveau : liens, ou groupes dont les colonnes contiennent
// des sous-groupes {label, columns: [[liens]]}
const { elements: menu } = storeToRefs(menuStore)
const recherche = ref('')

onMounted(() => menuStore.charge())

function estExterne (item) {
  return /^[a-z]+:/i.test(item.target)
}

// l'ancien menu contient quelques cibles sans / initial
function chemin (item) {
  return item.target.startsWith('/') ? item.target : '/' + item.target
}

function cherche () {
  const q = recherche.value.trim()
  if (q) router.push({ name: 'recherche', query: { q } })
}

function imprime () {
  window.print()
}

async function deconnecte () {
  await auth.deconnecte()
  router.push({ name: 'accueil' })
}
</script>

<template>
  <nav class="topmenu print-hidden">
    <div class="entrees">
      <template v-for="item in menu" :key="item.label">
        <template v-if="item.type === 'link'">
          <a v-if="estExterne(item)" :href="item.target" :target="item.open_ext ? '_blank' : null" rel="noopener">{{ item.label }}</a>
          <router-link v-else :to="chemin(item)">{{ item.label }}</router-link>
        </template>
        <div v-else class="ddwn">
          <button type="button" class="dropbtn">{{ item.label }}</button>
          <div class="ddlargemenu">
            <template v-for="(colonne, i) in item.columns" :key="i">
              <div v-for="groupe in colonne" :key="groupe.label" :class="'cols' + item.columns.length">
                <template v-if="groupe.type === 'link'">
                  <a v-if="estExterne(groupe)" :href="groupe.target" :target="groupe.open_ext ? '_blank' : null" rel="noopener">{{ groupe.label }}</a>
                  <router-link v-else :to="chemin(groupe)">{{ groupe.label }}</router-link>
                </template>
                <template v-else>
                  <h1>{{ groupe.label }}</h1>
                  <div v-for="(liens, j) in groupe.columns" :key="j" :class="'cols' + groupe.columns.length">
                    <template v-for="lien in liens.filter((l) => l.type === 'link')" :key="lien.label">
                      <a v-if="estExterne(lien)" :href="lien.target" :target="lien.open_ext ? '_blank' : null" rel="noopener">{{ lien.label }}</a>
                      <router-link v-else :to="chemin(lien)">{{ lien.label }}</router-link>
                    </template>
                  </div>
                </template>
              </div>
            </template>
          </div>
        </div>
      </template>
    </div>

    <div class="outils">
      <form role="search" @submit.prevent="cherche">
        <input v-model="recherche" type="search" placeholder="Rechercher…" aria-label="Rechercher dans l'intranet">
      </form>
      <button type="button" class="mini" title="Imprimer cette page" @click="imprime">Imprimer</button>
      <router-link v-if="auth.estConnecte" class="mini" :to="{ name: 'edition-menu' }" title="Modifier le menu">Menu</router-link>
      <button v-if="auth.estConnecte" type="button" class="mini" title="Se déconnecter" @click="deconnecte">
        {{ auth.user.name }} · Déconnexion
      </button>
      <router-link v-else class="mini" :to="{ name: 'login', query: { retour: $route.fullPath } }">Connexion</router-link>
    </div>
  </nav>
</template>

<style scoped>
.topmenu {
  position: fixed;
  top: 0;
  z-index: 100;
  display: flex;
  justify-content: space-between;
  width: 100%;
  min-height: var(--hauteur-menu);
  background-color: var(--schiste);
}

.entrees,
.outils {
  display: flex;
  flex-wrap: wrap;
  align-items: stretch;
}

.topmenu a,
.topmenu button {
  display: inline-block;
  min-width: 130px;
  padding: 7px 8px;
  border: 0;
  background: none;
  color: var(--neige);
  font-weight: bold;
  text-align: center;
  text-decoration: none;
  cursor: pointer;
  transition: background-color 0.3s linear;
}

.topmenu a:hover,
.topmenu button:hover,
.topmenu a:focus-visible,
.topmenu button:focus-visible {
  background-color: var(--orange-pnc);
}

.topmenu .mini {
  min-width: 30px;
}

.outils form {
  display: flex;
  align-items: center;
  padding: 0 8px;
}

.outils input {
  width: 14em;
  padding: 2px 8px;
  border: 0;
  border-radius: 3px;
}

/* menu déroulant sur toute la largeur */
.ddlargemenu {
  position: fixed;
  left: 0;
  z-index: 1;
  display: none;
  width: 100%;
  max-height: 25em;
  padding: 0 20px 1em;
  overflow: auto;
  background-color: var(--menu-fond);
  box-shadow: 0 8px 16px 0 rgba(0, 0, 0, 0.4);
}

.ddwn:hover .ddlargemenu,
.ddwn:focus-within .ddlargemenu {
  display: block;
}

.ddlargemenu h1 {
  margin: 0.8em 0 0.3em;
  color: var(--orange-pnc);
  font-size: 1.2em;
  font-variant: small-caps;
  text-decoration: underline;
}

.ddlargemenu a {
  display: block;
  min-width: 0;
  color: var(--schiste);
  text-align: left;
}

.ddlargemenu a:hover,
.ddlargemenu a:focus-visible {
  color: var(--neige);
}

.cols1,
.cols2,
.cols3,
.cols4 {
  float: left;
}
.cols1 { width: 100%; }
.cols2 { width: 50%; }
.cols3 { width: 33%; }
.cols4 { width: 25%; }
</style>
