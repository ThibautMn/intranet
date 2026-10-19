<script setup>
import { onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/store/auth'
import { useMenuStore } from '@/store/menu'

const auth = useAuthStore()
const menuStore = useMenuStore()
const route = useRoute()
const router = useRouter()

// éléments de premier niveau : liens, ou groupes dont les colonnes contiennent
// des sous-groupes {label, columns: [[liens]]}
const { elements: menu } = storeToRefs(menuStore)
const recherche = ref('')
// petit écran : liste des entrées dépliée
const ouvert = ref(false)
// groupe dont le panneau vient de servir : il reste replié tant que la souris ne l'a pas quitté
const replie = ref(null)

onMounted(() => menuStore.charge())

watch(() => route.fullPath, () => {
  ouvert.value = false
})

function replieGroupe (item, event) {
  if (!event.target.closest('a')) return
  replie.value = item
  document.activeElement?.blur()
}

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
  <nav class="topmenu print-hidden" :class="{ ouvert }" aria-label="Menu principal">
    <button type="button" class="burger" :aria-expanded="ouvert" aria-label="Afficher le menu" @click="ouvert = !ouvert">
      <i :class="ouvert ? 'pi pi-times' : 'pi pi-bars'" aria-hidden="true" />
    </button>

    <div class="entrees">
      <template v-for="item in menu" :key="item.label">
        <template v-if="item.type === 'link'">
          <a v-if="estExterne(item)" class="entree" :href="item.target" :target="item.open_ext ? '_blank' : null" rel="noopener">{{ item.label }}</a>
          <router-link v-else class="entree" :to="chemin(item)">{{ item.label }}</router-link>
        </template>
        <div v-else class="ddwn" :class="{ replie: replie === item }" @mouseleave="replie = null">
          <button type="button" class="entree dropbtn" aria-haspopup="true">
            {{ item.label }} <i class="pi pi-angle-down" aria-hidden="true" />
          </button>
          <div class="ddlargemenu" @click="replieGroupe(item, $event)">
            <div class="panneau">
              <div v-for="(colonne, i) in item.columns" :key="i" class="colonne">
                <div v-for="groupe in colonne" :key="groupe.label" class="groupe">
                  <template v-if="groupe.type === 'link'">
                    <a v-if="estExterne(groupe)" :href="groupe.target" :target="groupe.open_ext ? '_blank' : null" rel="noopener">{{ groupe.label }}</a>
                    <router-link v-else :to="chemin(groupe)">{{ groupe.label }}</router-link>
                  </template>
                  <template v-else>
                    <h1 v-if="groupe.label.trim()">{{ groupe.label }}</h1>
                    <div class="liens">
                      <div v-for="(liens, j) in groupe.columns" :key="j">
                        <template v-for="lien in liens.filter((l) => l.type === 'link')" :key="lien.label">
                          <a v-if="estExterne(lien)" :href="lien.target" :target="lien.open_ext ? '_blank' : null" rel="noopener">{{ lien.label }}</a>
                          <router-link v-else :to="chemin(lien)">{{ lien.label }}</router-link>
                        </template>
                      </div>
                    </div>
                  </template>
                </div>
              </div>
            </div>
          </div>
        </div>
      </template>
    </div>

    <div class="outils">
      <form role="search" @submit.prevent="cherche">
        <i class="pi pi-search" aria-hidden="true" />
        <InputText v-model="recherche" type="search" placeholder="Rechercher…" aria-label="Rechercher dans l'intranet" />
      </form>
      <Button v-tooltip.bottom="'Imprimer cette page'" class="imprimer" icon="pi pi-print" text rounded aria-label="Imprimer cette page" @click="imprime" />
      <template v-if="auth.estConnecte">
        <Button
          as="router-link"
          v-tooltip.bottom="'Mes pages'"
          text rounded
          icon="pi pi-file"
          aria-label="Mes pages"
          :to="{ name: 'mes-pages' }"
        />
        <Button
          as="router-link"
          v-if="auth.estAdmin"
          v-tooltip.bottom="'Pages orphelines'"
          text rounded
          icon="pi pi-link"
          aria-label="Pages orphelines"
          :to="{ name: 'pages-orphelines' }"
        />
        <Button
          as="router-link"
          v-if="auth.estAdmin"
          v-tooltip.bottom="'Capsules informatives'"
          text rounded
          icon="pi pi-lightbulb"
          aria-label="Capsules informatives"
          :to="{ name: 'capsules' }"
        />
        <Button
          as="router-link"
          v-if="auth.estAdmin"
          v-tooltip.bottom="'Modifier le menu'"
          text rounded
          icon="pi pi-sliders-h"
          aria-label="Modifier le menu"
          :to="{ name: 'edition-menu' }"
        />
        <Button
          v-tooltip.bottom="'Se déconnecter'"
          class="compte"
          :label="auth.user.name"
          icon="pi pi-sign-out"
          icon-pos="right"
          text
          @click="deconnecte"
        />
      </template>
      <Button
        as="router-link"
        v-else
        class="compte" text
        icon="pi pi-sign-in"
        label="Connexion"
        :to="{ name: 'login', query: { retour: $route.fullPath } }"
      />
    </div>
  </nav>
</template>

<style scoped>
.topmenu {
  position: fixed;
  top: 0;
  z-index: 100;
  display: flex;
  gap: 1rem;
  align-items: stretch;
  justify-content: space-between;
  width: 100%;
  min-height: var(--hauteur-menu);
  padding: 0 0.75rem;
  background-color: var(--schiste);
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.25);
}

.entrees,
.outils {
  display: flex;
  align-items: stretch;
}

.entrees {
  flex-wrap: wrap;
}

.outils {
  gap: 0.25rem;
  align-items: center;
}

.ddwn {
  display: flex;
}

.entree,
.burger {
  display: inline-flex;
  gap: 0.35rem;
  align-items: center;
  padding: 0 1.8rem;
  border: 0;
  background: none;
  color: var(--neige);
  font: inherit;
  font-size: 1.1rem;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: background-color 0.2s, box-shadow 0.2s;
}

.entree:hover,
.entree:focus-visible,
.ddwn:hover .dropbtn,
.ddwn:focus-within .dropbtn,
.entree.router-link-exact-active {
  outline: 0;
  background-color: rgba(255, 255, 255, 0.08);
  box-shadow: inset 0 -3px 0 var(--orange-pnc);
}

.burger {
  display: none;
  font-size: 1.2rem;
}

/* outils sur fond sombre */
.outils :deep(.p-button.p-button-text) {
  color: var(--neige);
}

.outils :deep(.p-button.p-button-text:hover),
.outils :deep(.p-button.p-button-text:focus-visible) {
  background-color: rgba(255, 255, 255, 0.14);
}

.outils form {
  position: relative;
}

.outils form > i {
  position: absolute;
  top: 50%;
  left: 0.7rem;
  transform: translateY(-50%);
  pointer-events: none;
}

.outils :deep(.p-inputtext) {
  width: 20rem;
  padding-left: 2.2rem;
  border-color: transparent;
  background-color: rgba(255, 255, 255, 0.12);
  color: var(--neige);
}

.outils :deep(.p-inputtext::placeholder),
.outils form > i {
  color: rgba(255, 255, 255, 0.65);
}

.outils :deep(.p-inputtext:focus) {
  background-color: #fff;
  color: var(--p-text-color);
}

.outils form:focus-within > i {
  color: var(--p-text-muted-color);
}

/* menu déroulant sur toute la largeur, qui descend comme un ascenseur :
   display ne s'anime pas, le panneau est donc masqué par clip-path + visibility */
.ddlargemenu {
  position: fixed;
  top: var(--hauteur-menu);
  left: 0;
  z-index: 1;
  visibility: hidden;
  width: 100%;
  max-height: calc(100vh - var(--hauteur-menu) - 2rem);
  overflow: auto;
  border-bottom: 3px solid var(--orange-pnc);
  background-color: var(--p-content-background);
  box-shadow: 0 12px 24px rgba(15, 23, 42, 0.18);
  clip-path: inset(0 0 100% 0);
  transition: clip-path 0.3s cubic-bezier(0.4, 0, 0.2, 1), visibility 0s linear 0.3s;
}

.panneau {
  transform: translateY(-0.75rem);
  opacity: 0;
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.2s;
}

.ddwn:hover .ddlargemenu,
.ddwn:focus-within .ddlargemenu {
  visibility: visible;
  /* marge négative en bas pour ne pas couper l'ombre */
  clip-path: inset(0 0 -2rem 0);
  transition: clip-path 0.35s cubic-bezier(0.2, 0.8, 0.2, 1), visibility 0s;
}

.ddwn:hover .panneau,
.ddwn:focus-within .panneau {
  transform: none;
  opacity: 1;
  transition: transform 0.35s cubic-bezier(0.2, 0.8, 0.2, 1) 0.05s, opacity 0.25s 0.05s;
}

.ddwn.replie .ddlargemenu {
  visibility: hidden;
  clip-path: inset(0 0 100% 0);
}

@media (prefers-reduced-motion: reduce) {
  .ddlargemenu,
  .panneau {
    transition: none !important;
  }
}

.panneau {
  display: flex;
  gap: 3rem;
  padding: 1.2rem 6% 1.5rem;
}

/* une colonne du menu ; ses groupes se placent côte à côte tant qu'il y a la place */
.colonne {
  display: flex;
  flex: 1;
  flex-wrap: wrap;
  gap: 1.2rem 3rem;
  align-content: flex-start;
}

/* les groupes et leurs colonnes de liens s'étirent pour occuper toute la largeur */
.groupe {
  flex: 1 1 auto;
}

.ddlargemenu h1 {
  margin: 0 0 0.5rem;
  padding-bottom: 0.35rem;
  border-bottom: 1px solid var(--p-content-border-color);
  color: var(--orange-pnc);
  font-size: 0.87rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.liens {
  display: flex;
  gap: 0 1.5rem;
}

.liens > div {
  flex: 1;
}

.ddlargemenu a {
  display: block;
  min-width: 11rem;
  margin: 0 -0.6rem;
  padding: 0.35rem 0.6rem;
  border-radius: 6px;
  color: var(--p-text-color);
  font-size: 1.07rem;
  text-decoration: none;
}

.ddlargemenu a:hover,
.ddlargemenu a:focus-visible {
  outline: 0;
  background-color: var(--p-surface-100);
  color: var(--p-primary-700);
}

@media (max-width: 1100px) {
  .outils :deep(.p-inputtext) {
    width: 12rem;
  }
  .outils :deep(.compte .p-button-label) {
    display: none;
  }
  .outils :deep(.compte .p-button-icon) {
    margin: 0;
  }
}

@media (max-width: 900px) {
  .topmenu {
    flex-wrap: wrap;
    gap: 0;
  }
  .burger {
    display: inline-flex;
    height: var(--hauteur-menu);
  }
  .outils {
    height: var(--hauteur-menu);
    margin-left: auto;
  }
  .imprimer {
    display: none;
  }
  .entrees {
    display: none;
    flex-direction: column;
    flex-wrap: nowrap;
    order: 3;
    width: 100%;
    max-height: calc(100vh - var(--hauteur-menu));
    padding-bottom: 0.5rem;
    overflow: auto;
  }
  .ouvert .entrees {
    display: flex;
  }
  .ddwn {
    flex-direction: column;
  }
  .entree {
    justify-content: space-between;
    padding: 0.7rem 1rem;
  }
  .ddlargemenu {
    position: static;
    display: none;
    visibility: visible;
    clip-path: none;
    transition: none;
    max-height: none;
    border-radius: 6px;
    box-shadow: none;
  }
  .ddwn:hover .ddlargemenu,
  .ddwn:focus-within .ddlargemenu {
    display: block;
    clip-path: none;
  }
  .ddwn.replie .ddlargemenu {
    display: none;
  }
  .panneau {
    transform: none;
    opacity: 1;
    transition: none;
  }
  .panneau,
  .liens {
    flex-direction: column;
    gap: 1rem;
  }
  .liens {
    gap: 0;
  }
}
</style>
