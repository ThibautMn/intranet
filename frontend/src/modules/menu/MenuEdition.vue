<script setup>
import { onMounted, ref } from 'vue'

import api from '@/core/api'
import { useMenuStore } from '@/store/menu'
import MenuColonne from './MenuColonne.vue'

const menuStore = useMenuStore()

// copie de travail : le menu affiché ne change qu'à l'enregistrement
const elements = ref([])
// 'charge' | 'ok' | 'erreur'
const etat = ref('charge')
const message = ref('')
const succes = ref(false)
const enCours = ref(false)

onMounted(async () => {
  try {
    elements.value = (await api.get('/menu/principal')).data
    etat.value = 'ok'
  } catch (err) {
    etat.value = 'erreur'
  }
})

async function enregistre () {
  enCours.value = true
  message.value = ''
  succes.value = false
  try {
    await menuStore.enregistre(elements.value)
    succes.value = true
  } catch (err) {
    message.value = "Le menu n'a pas pu être enregistré. Vos modifications sont conservées ici : réessayez."
  } finally {
    enCours.value = false
  }
}
</script>

<template>
  <p v-if="etat === 'erreur'" class="message" role="alert">Le menu n'a pas pu être chargé.</p>

  <form v-else-if="etat === 'ok'" class="edition" @submit.prevent="enregistre">
    <h1>Modifier le menu</h1>
    <p>
      Un groupe de premier niveau ouvre un panneau ; ses colonnes contiennent des groupes (les titres orange),
      dont les colonnes contiennent les liens.
    </p>

    <MenuColonne v-model="elements" />

    <p v-if="message" class="erreur" role="alert">{{ message }}</p>
    <p v-if="succes" role="status">Menu enregistré.</p>

    <div class="actions">
      <button type="submit" class="bouton principal" :disabled="enCours">Enregistrer</button>
      <router-link class="bouton" :to="{ name: 'accueil' }">Fermer</router-link>
    </div>
  </form>
</template>
