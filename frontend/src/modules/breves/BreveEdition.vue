<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useConfirm } from 'primevue/useconfirm'
import { useToast } from 'primevue/usetoast'

import api, { envoieFichier } from '@/core/api'
import { useChargement } from '@/core/chargement'
import { titreOnglet } from '@/core/onglet'
import EditeurHtml from '@/components/EditeurHtml.vue'
import EtatChargement from '@/components/EtatChargement.vue'

const props = defineProps({
  // identifiant de la brève à modifier ; absent pour une nouvelle brève
  id: { type: String, default: '' }
})

const router = useRouter()
const confirm = useConfirm()
const toast = useToast()

const { etat, charge } = useChargement()
const titre = ref('')
const contenu = ref('')
const message = ref('')
const enCours = ref(false)
// faux si la brève n'est pas à l'utilisateur (ni auteur ni admin) : lecture seule
const modifiable = ref(true)

const adresse = () => '/breves' + (props.id ? '/' + props.id : '')
const retour = () => ({ name: 'accueil' })

watch(() => props.id, () => {
  message.value = ''
  titreOnglet((props.id ? 'Modifier' : 'Ajouter') + ' une brève')
  if (!props.id) {
    titre.value = ''
    contenu.value = ''
    etat.value = 'ok'
    return
  }
  charge(async () => {
    const { data } = await api.get(adresse())
    titre.value = data.titre
    contenu.value = data.contenu
    modifiable.value = data.modifiable
  }, { absent: true })
}, { immediate: true })

// image insérée dans le texte : envoyée dans le dossier d'images des brèves
async function televerseImage (fichier) {
  const data = await envoieFichier('/breves/images', fichier)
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
      ? 'Le titre ne doit pas dépasser 255 caractères.'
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
  <EtatChargement :etat="etat" erreur="La brève n'a pas pu être chargée." absent="Cette brève n'existe pas ou a été supprimée.">
    <form class="edition carte" @submit.prevent="enregistre">
      <h1>{{ id ? 'Modifier une brève' : 'Ajouter une brève' }}</h1>

      <div class="champ">
        <label for="titre">Titre <span class="discret">(facultatif)</span></label>
        <InputText id="titre" v-model="titre" maxlength="255" fluid />
      </div>

      <div class="champ">
        <label id="libelle-contenu">Contenu</label>
        <EditeurHtml id="contenu" v-model="contenu" libelle-par="libelle-contenu" :televerse-image="televerseImage" />
      </div>

      <Message v-if="!modifiable" severity="warn" :closable="false">Seul l'auteur de cette brève ou un administrateur peut la modifier.</Message>
      <Message v-if="message" severity="error" :closable="false">{{ message }}</Message>

      <div class="actions">
        <Button type="submit" label="Enregistrer" icon="pi pi-check" size="large" :loading="enCours" :disabled="!modifiable" />
        <Button as="router-link" severity="secondary" outlined label="Annuler" size="large" :to="retour()" />
        <Button v-if="id && modifiable" class="a-droite" severity="secondary" outlined label="Archiver" icon="pi pi-inbox" size="large" :disabled="enCours" @click="archive" />
      </div>
    </form>
  </EtatChargement>
</template>
