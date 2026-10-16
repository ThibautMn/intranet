<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/store/auth'
import { annuaireActif } from './annuaire'
import ChampAnnuaire from './ChampAnnuaire.vue'

// Encart de l'accueil : recherche dans l'annuaire, résultats sur la page Annuaire.
// Absent si l'annuaire n'est pas configuré ; réservé aux utilisateurs connectés, comme dans tizoutis.
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const actif = ref(false)

onMounted(async () => {
  actif.value = await annuaireActif()
})

function ouvre (entite) {
  router.push({ name: 'annuaire', query: { s: entite.id } })
}
</script>

<template>
  <aside v-if="actif" class="encart-annuaire carte print-hidden">
    <h1>
      <router-link :to="{ name: 'annuaire' }"><i class="pi pi-address-book" aria-hidden="true" /> Annuaire</router-link>
    </h1>
    <ChampAnnuaire v-if="auth.estConnecte" @choisi="ouvre" />
    <p v-else class="discret">
      <router-link :to="{ name: 'login', query: { retour: route.fullPath } }">Connectez-vous</router-link>
      pour consulter l'annuaire.
    </p>
  </aside>
</template>

<style scoped>
.encart-annuaire {
  padding: 1.2rem 1.3rem;
}

h1 {
  margin: 0 0 0.6rem;
  font-size: 1.2rem;
}

h1 a {
  color: inherit;
  text-decoration: none;
}

h1 a:hover {
  color: var(--p-primary-700);
}

h1 i {
  margin-right: 0.3rem;
  color: var(--orange-pnc);
}

p {
  margin: 0;
}
</style>
