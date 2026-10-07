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
  <EnTete v-if="!nu" />
  <div class="main-container" :class="{ nu }">
    <DernieresMaj v-if="!nu" />
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<style scoped>
.nu {
  margin-top: var(--hauteur-menu);
}

.nu .main-content {
  margin: 0;
}
</style>
