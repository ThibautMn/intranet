<script setup>
import { onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { termineOidc } from '@/core/oidc'
import { useAuthStore } from '@/store/auth'

// Page sur laquelle le fournisseur OpenID renvoie le navigateur
// (/auth?code=…&state=…, ou /auth?error=…&state=… s'il refuse)
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

onMounted(async () => {
  const demande = termineOidc(route.query.state)
  // connexion silencieuse sans succès (pas connecté à Échange…) : page de
  // connexion ordinaire, sans message d'erreur
  if (demande?.silencieux && !route.query.code) {
    router.replace({ name: 'login', query: { retour: demande.retour } })
    return
  }
  if (!demande || !route.query.code) {
    router.replace({ name: 'login', query: { err: 'refus' } })
    return
  }
  try {
    await auth.connecteOidc(route.query.code, demande.verifier)
    router.replace(demande.retour)
  } catch (err) {
    const motif = err.response?.status === 403 ? 'inconnu' : 'injoignable'
    router.replace({ name: 'login', query: { err: motif, retour: demande.retour } })
  }
})
</script>

<template>
  <div class="chargement" role="status">
    <ProgressSpinner aria-label="Connexion en cours" />
  </div>
</template>
