<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import api from '@/core/api'
import { demarreOidc } from '@/core/oidc'
import { useAuthStore } from '@/store/auth'

const MESSAGES = {
  refus: 'Identifiant ou mot de passe incorrect.',
  inconnu: "Votre compte n'a pas été trouvé dans l'annuaire.",
  injoignable: "Le service d'authentification est injoignable. Réessayez plus tard."
}

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const login = ref('')
const passwd = ref('')
const erreur = ref(MESSAGES[route.query.err] || '')
const enCours = ref(false)
const oidc = ref({ enabled: false, provider: '' })

// page où revenir après connexion (chemin interne uniquement)
function retour () {
  const cible = route.query.retour
  return typeof cible === 'string' && cible.startsWith('/') && !cible.startsWith('//') ? cible : '/'
}

onMounted(async () => {
  try {
    oidc.value = (await api.get('/auth/oidc/config')).data
  } catch (err) {
    // bouton « Échange » simplement absent si l'API ne répond pas
  }
})

async function connecte () {
  erreur.value = ''
  enCours.value = true
  try {
    await auth.connecte(login.value, passwd.value)
    router.replace(retour())
  } catch (err) {
    erreur.value = err.response?.status === 403 ? MESSAGES.refus : MESSAGES.injoignable
  } finally {
    enCours.value = false
  }
}

async function connecteOidc () {
  erreur.value = ''
  try {
    await demarreOidc(retour())
  } catch (err) {
    erreur.value = MESSAGES.injoignable
  }
}
</script>

<template>
  <main class="login">
    <h1>Connexion</h1>

    <p v-if="erreur" class="erreur" role="alert">{{ erreur }}</p>

    <button v-if="oidc.enabled" type="button" @click="connecteOidc">
      Se connecter avec {{ oidc.provider }}
    </button>

    <form @submit.prevent="connecte">
      <label>
        Identifiant
        <input v-model.trim="login" type="text" autocomplete="username" required>
      </label>
      <label>
        Mot de passe
        <input v-model="passwd" type="password" autocomplete="current-password" required>
      </label>
      <button type="submit" :disabled="enCours">Se connecter</button>
    </form>
  </main>
</template>

<style scoped>
.login {
  max-width: 22rem;
  margin: 3rem auto;
}
.login form,
.login label {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}
.login form {
  gap: 0.75rem;
  margin-top: 1.5rem;
}
.erreur {
  color: #b00020;
}
</style>
