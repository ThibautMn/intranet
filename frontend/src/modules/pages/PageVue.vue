<script setup>
import { ref, watch } from 'vue'

import api from '@/core/api'
import { useChargement } from '@/core/chargement'
import { formatJourHeure } from '@/core/dates'
import { titreOnglet } from '@/core/onglet'
import { useAuthStore } from '@/store/auth'
import { adressePage } from './pages'
import ContenuMd from '@/components/ContenuMd.vue'
import EtatChargement from '@/components/EtatChargement.vue'

const auth = useAuthStore()

const props = defineProps({
  slug: { type: String, required: true }
})

const page = ref(null)
const { etat, charge } = useChargement()

watch(() => props.slug, (slug) => {
  page.value = null
  charge(async () => {
    page.value = (await api.get(adressePage(slug))).data
    titreOnglet(page.value.titre)
  }, { absent: true })
}, { immediate: true })
</script>

<template>
  <EtatChargement :etat="etat" erreur="La page n'a pas pu être chargée. Réessayez dans un instant.">
    <!-- bouton à droite de la fenêtre, hors de la carte, qui reste sous le
         menu pendant le défilement ; son libellé se déplie au survol -->
    <div v-if="etat === 'ok' && auth.estConnecte" class="modifier print-hidden">
      <Button
        as="router-link"
        rounded outlined size="large"
        icon="pi pi-file-edit"
        label="Modifier la page"
        :to="{ name: 'edition-page', params: { slug } }"
      />
    </div>
    <article v-if="etat === 'ok'" class="text-content carte" :class="{ modifiable: auth.estConnecte }">
      <ContenuMd :html="page.html" />
      <footer class="page-footer">
        <span class="discret">
          Dernière modification le {{ formatJourHeure(page.date_modification) }}
          <template v-if="page.auteur_modification">par {{ page.auteur_modification }}</template>
        </span>
      </footer>
    </article>

    <div v-else class="carte absente">
      <i class="pi pi-compass" aria-hidden="true" />
      <h1>Cette page n'existe pas !</h1>
      <p>Si vous avez entré directement l'adresse, vérifiez qu'il n'y a pas de coquille.</p>
      <p>Si vous avez suivi un lien, alors ce lien était cassé. Merci de le signaler.</p>
      <p v-if="auth.estConnecte">
        <Button as="router-link" icon="pi pi-plus" label="Créer cette page" :to="{ name: 'edition-page', params: { slug } }" />
      </p>
    </div>
  </EtatChargement>
</template>

<style scoped>
/* conteneur de hauteur nulle collé sous le menu, de la largeur du contenu
   (centré dans la fenêtre) : le bouton en sort pour se placer contre le bord
   droit de la fenêtre, sans décaler la carte */
.modifier {
  position: sticky;
  top: calc(var(--hauteur-menu) + 0.75rem);
  z-index: 2;
  height: 0;
}

.modifier .p-button {
  position: absolute;
  top: 0;
  right: calc((100% - 100vw) / 2 + 1rem);
  gap: 0;
  min-width: 3.5rem;
  min-height: 3.5rem;
  border-width: 2px;
  border-color: var(--orange-pnc);
  background: var(--p-content-background);
  color: var(--p-text-color);
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.15);
}

.modifier .p-button:hover {
  border-color: var(--orange-pnc);
  background: var(--p-primary-50);
  color: var(--p-text-color);
}

.modifier :deep(.p-button-icon) {
  color: var(--orange-pnc);
  font-size: 1.9rem;
}

.modifier :deep(.p-button-label) {
  max-width: 0;
  overflow: hidden;
  white-space: nowrap;
  transition: max-width 0.25s ease, margin-left 0.25s ease;
}

.modifier .p-button:hover :deep(.p-button-label),
.modifier .p-button:focus-visible :deep(.p-button-label) {
  max-width: 12rem;
  margin-left: 0.5rem;
}

/* place laissée à droite de la carte pour le bouton */
.modifiable {
  margin-right: 4.5rem;
}

/* petits écrans : le bouton passe sur la carte, sans recouvrir le titre */
@media (max-width: 900px) {
  .modifiable {
    margin-right: 0;
  }
  .modifiable :deep(h1:first-of-type) {
    padding-right: 4rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .modifier :deep(.p-button-label) {
    transition: none;
  }
}

.text-content :deep(h1) {
  padding-bottom: 0.4em;
  border-bottom: 1px solid var(--p-content-border-color);
}

.text-content :deep(h1:first-of-type) {
  margin-top: 0;
  border-bottom: 3px solid var(--orange-pnc);
}

.text-content :deep(h2) {
  padding-bottom: 0.3em;
  border-bottom: 1px solid var(--p-content-border-color);
}

.text-content :deep(img) {
  display: block;
  margin: 2rem auto;
  border-radius: 6px;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.15);
}

.page-footer {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: center;
  justify-content: space-between;
  margin-top: 4rem;
  padding-top: 1rem;
  border-top: 1px solid var(--p-content-border-color);
}

.absente {
  text-align: center;
}

.absente > i {
  margin-top: 1rem;
  color: var(--orange-pnc);
  font-size: 3rem;
}
</style>
