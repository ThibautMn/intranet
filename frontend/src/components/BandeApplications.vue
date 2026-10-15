<script setup>
import { computed } from 'vue'
import { storeToRefs } from 'pinia'

import { groupeMenu, useMenuStore } from '@/store/menu'

// Bande de l'accueil : les liens d'un groupe du menu (ex. « Applications internes »
// de la Boite à outils), avec l'icône et la description saisies dans l'éditeur de menu.
// Le menu est chargé par MenuPrincipal.
const props = defineProps({
  // libellé du groupe, qui sert aussi de titre
  groupe: { type: String, required: true },
  // icône du titre
  icone: { type: String, default: 'pi pi-th-large' },
  // menu à afficher à la place de celui du store (aperçu dans l'éditeur de menu)
  elements: { type: Array, default: null },
  // aperçu : liens inactifs
  apercu: { type: Boolean, default: false }
})

const { elements: menu } = storeToRefs(useMenuStore())

const applications = computed(() => {
  const groupe = groupeMenu(props.elements || menu.value, props.groupe)
  return groupe ? groupe.columns.flat().filter((l) => l.type === 'link') : []
})

function estExterne (lien) {
  return /^[a-z]+:/i.test(lien.target)
}

// l'ancien menu contient quelques cibles sans / initial
function chemin (lien) {
  return lien.target.startsWith('/') ? lien.target : '/' + lien.target
}
</script>

<template>
  <aside v-if="applications.length" class="applications carte print-hidden" :class="{ apercu }">
    <h1><i :class="icone" aria-hidden="true" /> {{ groupe }}</h1>
    <ul>
      <!-- toute la ligne mène à l'outil (le lien du titre la recouvre) ; la notice est un lien à part -->
      <li v-for="lien in applications" :key="lien.label + lien.target" class="application" :title="lien.description || null">
        <span class="icone"><i :class="lien.icone || 'pi pi-external-link'" aria-hidden="true" /></span>
        <span class="texte">
          <component
            :is="apercu ? 'span' : estExterne(lien) ? 'a' : 'router-link'"
            v-bind="apercu ? {} : estExterne(lien)
              ? { href: lien.target, target: lien.open_ext ? '_blank' : null, rel: 'noopener' }
              : { to: chemin(lien) }"
            class="titre"
          >{{ lien.label }}</component>
          <span v-if="lien.description || lien.notice" class="description">
            <span v-if="lien.description" class="texte-description">{{ lien.description }}</span>
            <template v-if="lien.notice">
              {{ ' ' }}<component
                :is="apercu ? 'span' : 'a'"
                v-bind="apercu ? {} : { href: lien.notice, target: '_blank', rel: 'noopener' }"
                class="notice"
                :title="'Notice de ' + lien.label"
              >(notice)</component>
            </template>
          </span>
        </span>
      </li>
    </ul>
  </aside>
</template>

<style scoped>
.applications {
  padding: 1.2rem 0.8rem;
}

h1 {
  margin: 0 0 0.6rem 0.5rem;
  font-size: 1.2rem;
}

h1 i {
  margin-right: 0.3rem;
  color: var(--orange-pnc);
}

ul {
  margin: 0;
  padding: 0;
  list-style: none;
}

.application {
  position: relative;
  display: flex;
  gap: 0.8rem;
  align-items: center;
  padding: 0.55rem 0.5rem;
  border-radius: 8px;
  color: var(--p-text-color);
  text-decoration: none;
  transition: background-color 0.2s;
}

.application:hover,
.application:focus-within {
  background-color: var(--p-surface-100);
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
  transition: background-color 0.2s, color 0.2s;
}

.icone i {
  font-size: 1.5rem;
}

.application:hover .icone,
.application:focus-within .icone {
  background-color: var(--orange-pnc);
  color: #fff;
}

.texte {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.titre {
  color: var(--p-text-color);
  font-weight: 600;
  text-decoration: none;
}

.titre:focus-visible {
  outline: 0;
}

/* le lien du titre couvre toute la ligne */
a.titre::after {
  position: absolute;
  inset: 0;
  border-radius: 8px;
  content: '';
}

.application:hover .titre,
.application:focus-within .titre {
  color: var(--p-primary-700);
}

/* au-dessus du lien du titre */
.notice {
  position: relative;
  z-index: 1;
  color: var(--p-primary-700);
  font-weight: 600;
  text-decoration: none;
}

a.notice:hover,
a.notice:focus-visible {
  outline: 0;
  text-decoration: underline;
}

/* deux lignes au plus */
.description {
  display: -webkit-box;
  overflow: hidden;
  color: var(--p-text-muted-color);
  font-size: 0.9rem;
  line-height: 1.3;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
}

/* écran moyen : bande étroite, sans les descriptions (reprises en infobulle) */
@media (max-width: 1350px) and (min-width: 901px) {
  /* la notice reste */
  .applications:not(.apercu) .description {
    display: block;
  }
  .applications:not(.apercu) .texte-description {
    display: none;
  }
}

/* petit écran : tuiles sous les brèves */
@media (max-width: 900px) {
  ul {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(15rem, 1fr));
  }
}
</style>
