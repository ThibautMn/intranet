<script setup>
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/store/auth'

const auth = useAuthStore()
const router = useRouter()

async function deconnecte () {
  await auth.deconnecte()
  router.push({ name: 'accueil' })
}
</script>

<template>
  <header class="entete">
    <router-link :to="{ name: 'accueil' }">Intranet</router-link>
    <span v-if="auth.estConnecte">
      {{ auth.user.name }}
      <button type="button" @click="deconnecte">Se déconnecter</button>
    </span>
    <router-link v-else :to="{ name: 'login' }">Se connecter</router-link>
  </header>
  <router-view />
</template>

<style scoped>
.entete {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.5rem 1rem;
  border-bottom: 1px solid #ccc;
}
</style>
