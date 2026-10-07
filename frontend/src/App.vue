<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

import DernieresMaj from '@/components/DernieresMaj.vue'
import EnTete from '@/components/EnTete.vue'
import MenuPrincipal from '@/components/MenuPrincipal.vue'

const route = useRoute()

// meta.nu : page sans bandeau ni colonne latérale (connexion)
const nu = computed(() => Boolean(route.meta.nu))
</script>

<template>
  <MenuPrincipal />
  <!-- grand bandeau sur l'accueil, bandeau réduit ailleurs -->
  <EnTete v-if="!nu" :reduit="route.name !== 'accueil'" />
  <div class="main-container" :class="{ nu }">
    <DernieresMaj v-if="!nu" />
    <main class="main-content">
      <router-view />
    </main>
  </div>
  <Toast />
  <ConfirmDialog />
</template>

<style scoped>
.nu {
  margin-top: var(--hauteur-menu);
}
</style>
