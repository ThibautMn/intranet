<script setup>
import BandeApplications from '@/components/BandeApplications.vue'
import DernieresMaj from '@/components/DernieresMaj.vue'
import ListeBreves from '@/components/ListeBreves.vue'
import EncartAnnuaire from '@/modules/annuaire/EncartAnnuaire.vue'
import { GROUPES_ACCUEIL } from '@/store/menu'
</script>

<template>
  <div class="accueil">
    <div class="outils">
      <EncartAnnuaire />
      <BandeApplications v-for="g in GROUPES_ACCUEIL" :key="g.label" :groupe="g.label" :icone="g.icone" />
    </div>
    <div class="fil">
      <ListeBreves depot="index" />
    </div>
    <DernieresMaj />
  </div>
</template>

<style scoped>
.accueil {
  display: flex;
  gap: 2rem;
  align-items: flex-start;
  padding-right: 1.5rem;
}

.fil {
  flex: 1;
  min-width: 0;
}

/* bandes des applications, à gauche ; défilent seules si elles dépassent l'écran */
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
  .accueil {
    flex-direction: column;
    align-items: stretch;
    gap: 1.5rem;
    padding-right: 0;
  }
  /* les brèves d'abord */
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
