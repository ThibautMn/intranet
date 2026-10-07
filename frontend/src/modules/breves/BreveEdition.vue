<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import api from '@/core/api'
import EditeurMd from '@/components/EditeurMd.vue'

const props = defineProps({
  depot: { type: String, required: true },
  // identifiant de la brève à modifier ; absent pour une nouvelle brève
  id: { type: String, default: '' }
})

const router = useRouter()

// 'charge' | 'ok' | 'absente' | 'erreur'
const etat = ref('charge')
const titre = ref('')
const contenu = ref('')
const message = ref('')
const enCours = ref(false)

const adresse = () => '/breves/' + encodeURIComponent(props.depot) + (props.id ? '/' + props.id : '')
const retour = () => props.depot === 'index' ? { name: 'accueil' } : { name: 'breves', params: { depot: props.depot } }

watch(() => [props.depot, props.id], async () => {
  message.value = ''
  document.title = (props.id ? 'Modifier' : 'Ajouter') + ' une brève — Intranet'
  if (!props.id) {
    titre.value = ''
    contenu.value = ''
    etat.value = 'ok'
    return
  }
  etat.value = 'charge'
  try {
    const { data } = await api.get(adresse())
    titre.value = data.titre
    contenu.value = data.contenu
    etat.value = 'ok'
  } catch (err) {
    etat.value = err.response?.status === 404 ? 'absente' : 'erreur'
  }
}, { immediate: true })

async function enregistre () {
  enCours.value = true
  message.value = ''
  try {
    const donnees = { titre: titre.value, contenu: contenu.value }
    await (props.id ? api.put(adresse(), donnees) : api.post(adresse(), donnees))
    router.push(retour())
  } catch (err) {
    message.value = err.response?.status === 400
      ? 'Le titre est obligatoire (255 caractères au plus).'
      : "L'enregistrement a échoué. Votre texte est conservé ici : réessayez."
  } finally {
    enCours.value = false
  }
}
</script>

<template>
  <p v-if="etat === 'absente'" class="message">Cette brève n'existe pas ou a été supprimée.</p>
  <p v-else-if="etat === 'erreur'" class="message" role="alert">La brève n'a pas pu être chargée.</p>

  <form v-else-if="etat === 'ok'" class="edition" @submit.prevent="enregistre">
    <h1>{{ id ? 'Modifier une brève' : 'Ajouter une brève' }}<small v-if="depot !== 'index'"> — fil « {{ depot }} »</small></h1>

    <div class="champ">
      <label for="titre">Titre</label>
      <input id="titre" v-model="titre" type="text" maxlength="255" required>
    </div>

    <div class="champ">
      <label for="contenu">Contenu</label>
      <EditeurMd id="contenu" v-model="contenu" />
    </div>

    <p v-if="message" class="erreur" role="alert">{{ message }}</p>

    <div class="actions">
      <button type="submit" class="bouton principal" :disabled="enCours">Enregistrer</button>
      <router-link class="bouton" :to="retour()">Annuler</router-link>
    </div>
  </form>
</template>
