<script setup>
import BandeApplications from '@/components/BandeApplications.vue'
import EncartAnnuaire from '@/modules/annuaire/EncartAnnuaire.vue'
import { GROUPES_ACCUEIL } from '@/store/menu'

// Mise en page de l'accueil et de l'annuaire : colonne d'outils à gauche (annuaire,
// bandes des applications), contenu au centre (slot par défaut), et un encart
// facultatif à droite (slot « droite »).
</script>

<template>
  <div class="avec-outils">
    <div class="outils">
      <EncartAnnuaire />
      <BandeApplications v-for="g in GROUPES_ACCUEIL" :key="g.label" :groupe="g.label" :icone="g.icone" />
    </div>
    <div class="fil">
      <slot />
    </div>
    <slot name="droite" />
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

/* colonne d'outils, à gauche ; défile seule si elle dépasse l'écran */
.outils {
  position: sticky;
  top: calc(var(--hauteur-menu) + 1rem);
  display: flex;
  flex: 0 0 26rem;
  flex-direction: column;
  gap: 1.5rem;
  max-height: calc(100vh - var(--hauteur-menu) - 2rem);
  overflow: auto;
}

@media (max-width: 1350px) {
  .outils {
    flex-basis: 17rem;
  }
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
