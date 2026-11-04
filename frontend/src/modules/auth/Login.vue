<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { configOidc, demarreOidc } from '@/core/oidc'
import { useAuthStore } from '@/store/auth'

const MESSAGES = {
  refus: 'Identifiant ou mot de passe incorrect.',
  inconnu: "Votre compte n'a pas été trouvé dans l'annuaire.",
  injoignable: "Le service d'authentification est injoignable. Réessayez plus tard.",
  tentatives: 'Trop de tentatives de connexion. Patientez quelques instants avant de réessayer.'
}

// message selon le statut de la réponse de POST /auth/login
const MESSAGES_STATUT = { 403: MESSAGES.refus, 429: MESSAGES.tentatives }

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const login = ref('')
const passwd = ref('')
const erreur = ref(MESSAGES[route.query.err] || '')
const enCours = ref(false)
const oidc = ref({ enabled: false, provider: '', only: false })

// page où revenir après connexion (chemin interne uniquement)
function retour () {
  const cible = route.query.retour
  return typeof cible === 'string' && cible.startsWith('/') && !cible.startsWith('//') ? cible : '/'
}

onMounted(async () => {
  // bouton « Échange » simplement absent si l'API ne répond pas
  oidc.value = (await configOidc()) || oidc.value
})

async function connecte () {
  erreur.value = ''
  enCours.value = true
  try {
    await auth.connecte(login.value, passwd.value)
    router.replace(retour())
  } catch (err) {
    erreur.value = MESSAGES_STATUT[err.response?.status] || MESSAGES.injoignable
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
  <div class="login carte">
    <h1>Connexion</h1>

    <Message v-if="erreur" severity="error" :closable="false">{{ erreur }}</Message>

    <template v-if="oidc.enabled">
      <Button
        fluid
        :label="'Se connecter avec ' + oidc.provider"
        icon="pi pi-cloud"
        size="large"
        class="bouton-oidc"
        @click="connecteOidc"
      />
      <Divider v-if="!oidc.only" align="center">ou</Divider>
    </template>

    <form v-if="!oidc.only" @submit.prevent="connecte">
      <div class="champ">
        <label for="login">Identifiant</label>
        <InputText id="login" v-model.trim="login" autocomplete="username" required fluid />
      </div>
      <div class="champ">
        <label for="passwd">Mot de passe</label>
        <Password
          v-model="passwd"
          input-id="passwd"
          :feedback="false"
          toggle-mask
          fluid
          :input-props="{ autocomplete: 'current-password', required: true }"
        />
      </div>
      <Button type="submit" fluid label="Se connecter" icon="pi pi-sign-in" :loading="enCours" />
    </form>
  </div>
</template>

<style scoped>
.login {
  max-width: 24rem;
  margin: 3rem auto;
}

.bouton-oidc {
  font-weight: 700;
  padding-block: 0.9rem;
  box-shadow: 0 2px 6px rgb(0 0 0 / 25%);
}

.login h1 {
  margin-bottom: 1.5rem;
  text-align: center;
}
</style>
