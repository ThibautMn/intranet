<script setup>
import { onMounted, ref } from 'vue'
import { useToast } from 'primevue/usetoast'

import api from '@/core/api'
import { useMenuStore } from '@/store/menu'
import MenuColonne from './MenuColonne.vue'

const menuStore = useMenuStore()
const toast = useToast()

// copie de travail : le menu affiché ne change qu'à l'enregistrement
const elements = ref([])
// 'charge' | 'ok' | 'erreur'
const etat = ref('charge')
const message = ref('')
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
  try {
    await menuStore.enregistre(elements.value)
    toast.add({ severity: 'success', summary: 'Menu enregistré', life: 3000 })
  } catch (err) {
    message.value = "Le menu n'a pas pu être enregistré. Vos modifications sont conservées ici : réessayez."
  } finally {
    enCours.value = false
  }
}
</script>

<template>
  <Message v-if="etat === 'erreur'" severity="error" :closable="false">Le menu n'a pas pu être chargé.</Message>

  <form v-else-if="etat === 'ok'" class="edition carte" @submit.prevent="enregistre">
    <h1>Modifier le menu</h1>
    <p>
      Un groupe de premier niveau ouvre un panneau ; ses colonnes contiennent des groupes (les titres orange),
      dont les colonnes contiennent les liens.
    </p>

    <MenuColonne v-model="elements" />

    <Message v-if="message" severity="error" :closable="false">{{ message }}</Message>

    <div class="actions">
      <Button type="submit" label="Enregistrer" icon="pi pi-check" :loading="enCours" />
      <Button as="router-link" severity="secondary" outlined label="Fermer" :to="{ name: 'accueil' }" />
    </div>
  </form>
</template>
