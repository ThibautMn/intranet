<script setup>
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import EnTete from '@/components/EnTete.vue'
import MenuPrincipal from '@/components/MenuPrincipal.vue'
import { tenteOidcSilencieux } from '@/core/oidc'
import { useAuthStore } from '@/store/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

// session perdue (expirée côté serveur, déconnexion) sur une page réservée :
// reconnexion par Échange si on y est encore connecté, sinon page de connexion
watch(() => auth.estConnecte, async (connecte) => {
  if (!connecte && auth.pret && !route.meta.public) {
    const retour = route.fullPath
    if (await tenteOidcSilencieux(retour)) return
    router.replace({ name: 'login', query: { retour } })
  }
})

// meta.nu : page sans bandeau (connexion)
const nu = computed(() => Boolean(route.meta.nu))
// meta.pleineLargeur : contenu sur toute la largeur de l'écran (accueil)
const pleineLargeur = computed(() => Boolean(route.meta.pleineLargeur))
</script>

<template>
  <MenuPrincipal />
  <!-- grand bandeau sur l'accueil, bandeau réduit ailleurs -->
  <EnTete v-if="!nu" :reduit="route.name !== 'accueil'" />
  <div class="main-container" :class="{ nu, 'pleine-largeur': pleineLargeur }">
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

.pleine-largeur {
  max-width: none;
}

/* la marge droite est portée par la page (voir Accueil.vue) */
@media (min-width: 901px) {
  .pleine-largeur {
    padding-right: 0;
  }
}
</style>
