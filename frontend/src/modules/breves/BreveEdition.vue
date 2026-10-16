<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useConfirm } from 'primevue/useconfirm'
import { useToast } from 'primevue/usetoast'

import api from '@/core/api'
import EditeurHtml from '@/components/EditeurHtml.vue'

const props = defineProps({
  depot: { type: String, required: true },
  // identifiant de la brève à modifier ; absent pour une nouvelle brève
  id: { type: String, default: '' }
})

const router = useRouter()
const confirm = useConfirm()
const toast = useToast()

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

// image insérée dans le texte : envoyée dans le dossier d'images du fil
async function televerseImage (fichier) {
  const donnees = new FormData()
  donnees.append('fichier', fichier)
  const { data } = await api.post('/breves/' + encodeURIComponent(props.depot) + '/images', donnees)
  return data.url
}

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

function archive () {
  confirm.require({
    header: 'Archiver la brève',
    message: "La brève ne sera plus affichée nulle part, mais elle n'est pas supprimée.",
    icon: 'pi pi-inbox',
    acceptProps: { label: 'Archiver' },
    rejectProps: { label: 'Annuler', severity: 'secondary', text: true },
    accept: async () => {
      enCours.value = true
      message.value = ''
      try {
        await api.post(adresse() + '/archive')
        toast.add({ severity: 'success', summary: 'Brève archivée', life: 3000 })
        router.push(retour())
      } catch {
        message.value = "L'archivage a échoué."
      } finally {
        enCours.value = false
      }
    }
  })
}
</script>

<template>
  <Message v-if="etat === 'absente'" severity="warn" :closable="false">Cette brève n'existe pas ou a été supprimée.</Message>
  <Message v-else-if="etat === 'erreur'" severity="error" :closable="false">La brève n'a pas pu être chargée.</Message>

  <form v-else-if="etat === 'ok'" class="edition carte" @submit.prevent="enregistre">
    <h1>{{ id ? 'Modifier une brève' : 'Ajouter une brève' }}<small v-if="depot !== 'index'"> — fil « {{ depot }} »</small></h1>

    <div class="champ">
      <label for="titre">Titre</label>
      <InputText id="titre" v-model="titre" maxlength="255" required fluid />
    </div>

    <div class="champ">
      <label id="libelle-contenu">Contenu</label>
      <EditeurHtml id="contenu" v-model="contenu" libelle-par="libelle-contenu" :televerse-image="televerseImage" />
    </div>

    <Message v-if="message" severity="error" :closable="false">{{ message }}</Message>

    <div class="actions">
      <Button type="submit" label="Enregistrer" icon="pi pi-check" size="large" :loading="enCours" />
      <Button as="router-link" severity="secondary" outlined label="Annuler" size="large" :to="retour()" />
      <Button v-if="id" class="a-droite" severity="secondary" outlined label="Archiver" icon="pi pi-inbox" size="large" :disabled="enCours" @click="archive" />
    </div>
  </form>
</template>

<style scoped>
/* libellés et boutons agrandis, pour les yeux qui fatiguent */
.champ > label {
  font-size: 1.2rem;
}

.actions .p-button-secondary {
  color: var(--p-text-color);
}
</style>
