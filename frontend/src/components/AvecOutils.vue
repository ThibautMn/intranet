<script setup>
import { storeToRefs } from 'pinia'

import BandeApplications from '@/components/BandeApplications.vue'
import EncartAnnuaire from '@/modules/annuaire/EncartAnnuaire.vue'
import { useMenuStore } from '@/store/menu'

// Mise en page de l'accueil et de l'annuaire : colonne d'outils à gauche (annuaire,
// puis le slot facultatif « gauche »), contenu au centre (slot par défaut), et les
// bandes des applications à droite (masquées avec « sansApplications »).

const props = defineProps({
  // retire la colonne des applications (résultats de l'annuaire, qui ont besoin de place)
  sansApplications: { type: Boolean, default: false }
})

// les menus sont chargés par MenuPrincipal
const { bandes } = storeToRefs(useMenuStore())
</script>

<template>
  <div class="avec-outils">
    <div class="outils">
      <EncartAnnuaire />
      <slot name="gauche" />
    </div>
    <div class="fil">
      <slot />
    </div>
    <div v-if="bandes.length && !props.sansApplications" class="outils">
      <BandeApplications v-for="b in bandes" :key="b.label" :titre="b.label" :icone="b.icone" :liens="b.liens" />
    </div>
  </div>
</template>

<style scoped>
.avec-outils {
  display: flex;
  gap: 2rem;
  align-items: flex-start;
  padding-right: 1.5rem;
}

.fil {
  flex: 1;
  min-width: 0;
}

/* colonnes d'outils, de part et d'autre ; chacune défile seule si elle dépasse l'écran */
.outils {
  position: sticky;
  top: calc(var(--hauteur-menu) + 1rem);
  display: flex;
  /* suit la largeur de la fenêtre, pour laisser aux brèves la plus grande part */
  flex: 0 0 clamp(14rem, 20vw, 26rem);
  flex-direction: column;
  gap: 1.5rem;
  max-height: calc(100vh - var(--hauteur-menu) - 2rem);
  overflow: auto;
}

@media (max-width: 900px) {
  .avec-outils {
    flex-direction: column;
    align-items: stretch;
    gap: 1.5rem;
    padding-right: 0;
  }
  /* le contenu d'abord */
  .fil {
    order: -1;
  }
  .outils {
    position: static;
    flex-basis: auto;
    max-height: none;
    overflow: visible;
  }
}
</style>
