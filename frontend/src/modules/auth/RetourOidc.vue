<script setup>
import { onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { termineOidc } from '@/core/oidc'
import { useAuthStore } from '@/store/auth'

// Page sur laquelle le fournisseur OpenID renvoie le navigateur (/auth?code=…&state=…)
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

onMounted(async () => {
  const demande = termineOidc(route.query.state)
  if (!demande || !route.query.code) {
    router.replace({ name: 'login', query: { err: 'refus' } })
    return
  }
  try {
    await auth.connecteOidc(route.query.code, demande.verifier)
    router.replace(demande.retour)
  } catch (err) {
    const motif = err.response?.status === 403 ? 'inconnu' : 'injoignable'
    router.replace({ name: 'login', query: { err: motif } })
  }
})
</script>

<template>
  <div class="chargement" role="status">
    <ProgressSpinner aria-label="Connexion en cours" />
  </div>
</template>
