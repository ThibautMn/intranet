<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import api from '@/core/api'
import { formatJourHeure } from '@/core/dates'
import { useAuthStore } from '@/store/auth'
import EditeurMd from '@/components/EditeurMd.vue'

const props = defineProps({
  slug: { type: String, required: true }
})

const auth = useAuthStore()
const router = useRouter()

// 'charge' | 'ok' | 'erreur'
const etat = ref('charge')
const existe = ref(false)
const contenu = ref('')
const signaler = ref(true)
const fichiers = ref([])
const revisions = ref([])
const revisionChargee = ref(null)
const message = ref('')
const enCours = ref(false)
// progression du téléversement en cours (null : aucun)
const progression = ref(null)
const copie = ref(null)

watch(() => props.slug, async (slug) => {
  etat.value = 'charge'
  message.value = ''
  revisionChargee.value = null
  try {
    const { data } = await api.get('/pages/' + encodeURIComponent(slug))
    existe.value = true
    contenu.value = data.contenu
    fichiers.value = data.fichiers
    revisions.value = (await api.get(`/pages/${encodeURIComponent(slug)}/revisions`)).data
    etat.value = 'ok'
  } catch (err) {
    if (err.response?.status === 404) {
      existe.value = false
      contenu.value = ''
      fichiers.value = []
      revisions.value = []
      etat.value = 'ok'
    } else {
      etat.value = 'erreur'
    }
  }
  document.title = 'Édition de ' + slug + ' — Intranet'
}, { immediate: true })

async function enregistre () {
  enCours.value = true
  message.value = ''
  try {
    await api.put('/pages/' + encodeURIComponent(props.slug), {
      contenu: contenu.value,
      signaler: signaler.value
    })
    router.push({ name: 'page', params: { slug: props.slug } })
  } catch (err) {
    message.value = err.response?.data?.err === 'invalid slug'
      ? "Ce nom de page n'est pas utilisable (lettres, chiffres, tirets et tirets bas uniquement)."
      : "L'enregistrement a échoué. Votre texte est conservé ici : réessayez."
  } finally {
    enCours.value = false
  }
}

async function chargeRevision (revision) {
  try {
    const { data } = await api.get(`/pages/${encodeURIComponent(props.slug)}/revisions/${revision.id}`)
    contenu.value = data.contenu
    revisionChargee.value = revision
  } catch (err) {
    message.value = "Cette version n'a pas pu être chargée."
  }
}

async function supprimePage () {
  if (!window.confirm(`Supprimer définitivement la page « ${props.slug} », ses anciennes versions et ses fichiers ?`)) return
  try {
    await api.delete('/pages/' + encodeURIComponent(props.slug))
    router.push({ name: 'accueil' })
  } catch (err) {
    message.value = 'La suppression a échoué.'
  }
}

function lienMarkdown (fichier) {
  return `[${fichier.nom}](${fichier.url})`
}

async function copieLien (fichier) {
  await navigator.clipboard.writeText(lienMarkdown(fichier))
  copie.value = fichier.id
}

async function televerse (event) {
  const fichier = event.target.files[0]
  if (!fichier) return
  const donnees = new FormData()
  donnees.append('fichier', fichier)
  progression.value = 0
  message.value = ''
  try {
    const { data } = await api.post(`/pages/${encodeURIComponent(props.slug)}/fichiers`, donnees, {
      onUploadProgress: (e) => { progression.value = e.total ? Math.round(e.loaded / e.total * 100) : null }
    })
    fichiers.value = [...fichiers.value.filter((f) => f.id !== data.id), data]
      .sort((a, b) => a.nom.localeCompare(b.nom))
  } catch (err) {
    message.value = err.response?.status === 413
      ? 'Ce fichier est trop volumineux.'
      : "Le fichier n'a pas pu être envoyé."
  } finally {
    progression.value = null
    event.target.value = ''
  }
}

async function supprimeFichier (fichier) {
  if (!window.confirm(`Supprimer le fichier « ${fichier.nom} » ? Les liens vers ce fichier ne fonctionneront plus.`)) return
  try {
    await api.delete(`/pages/${encodeURIComponent(props.slug)}/fichiers/${fichier.id}`)
    fichiers.value = fichiers.value.filter((f) => f.id !== fichier.id)
  } catch (err) {
    message.value = "Le fichier n'a pas pu être supprimé."
  }
}
</script>

<template>
  <p v-if="etat === 'erreur'" class="message" role="alert">La page n'a pas pu être chargée. Réessayez dans un instant.</p>

  <form v-else-if="etat === 'ok'" class="edition" @submit.prevent="enregistre">
    <h1>{{ existe ? 'Modifier' : 'Créer' }} la page « {{ slug }} »</h1>

    <p v-if="revisionChargee" class="message">
      Le texte ci-dessous est la version du {{ formatJourHeure(revisionChargee.date) }}.
      Enregistrez pour la rétablir ; la version actuelle sera conservée dans l'historique.
    </p>

    <div class="champ">
      <label for="contenu">Contenu</label>
      <EditeurMd id="contenu" v-model="contenu" />
    </div>

    <p>
      <label><input v-model="signaler" type="checkbox"> Signaler la modification dans les dernières mises à jour</label>
    </p>

    <p v-if="message" class="erreur" role="alert">{{ message }}</p>

    <div class="actions">
      <button type="submit" class="bouton principal" :disabled="enCours">Enregistrer</button>
      <router-link v-if="existe" class="bouton" :to="{ name: 'page', params: { slug } }">Annuler</router-link>
      <router-link v-else class="bouton" :to="{ name: 'accueil' }">Annuler</router-link>
      <button v-if="existe && auth.estAdmin" type="button" class="bouton danger" @click="supprimePage">Supprimer la page</button>
    </div>

    <section>
      <h2>Fichiers</h2>
      <p v-if="!existe">Enregistrez d'abord la page pour pouvoir y joindre des fichiers.</p>
      <template v-else>
        <table v-if="fichiers.length" class="fichiers">
          <tbody>
            <tr v-for="fichier in fichiers" :key="fichier.id">
              <td><a :href="fichier.url" target="_blank" rel="noopener">{{ fichier.nom }}</a></td>
              <td><code>{{ lienMarkdown(fichier) }}</code></td>
              <td>
                <button type="button" class="bouton petit" @click="copieLien(fichier)">
                  {{ copie === fichier.id ? 'Copié' : 'Copier le lien' }}
                </button>
                <button type="button" class="bouton petit danger" @click="supprimeFichier(fichier)">Supprimer</button>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-else>Aucun fichier joint.</p>
        <p>
          <label for="televersement">Ajouter un fichier</label><br>
          <input id="televersement" type="file" :disabled="progression !== null" @change="televerse">
          <progress v-if="progression !== null" :value="progression" max="100" />
        </p>
      </template>
    </section>

    <section v-if="revisions.length">
      <h2>Versions précédentes ({{ revisions.length }})</h2>
      <ul class="revisions">
        <li v-for="revision in revisions" :key="revision.id">
          {{ formatJourHeure(revision.date) }}
          <template v-if="revision.auteur"> — {{ revision.auteur }}</template>
          <button type="button" class="bouton petit" @click="chargeRevision(revision)">Charger dans l'éditeur</button>
        </li>
      </ul>
    </section>
  </form>
</template>

<style scoped>
section {
  margin-top: 2.5em;
}

h2 {
  border-bottom: 1px solid var(--granit);
}

.fichiers td {
  padding: 0.2em 1em 0.2em 0;
  vertical-align: top;
}

.fichiers code {
  word-break: break-all;
}

.fichiers .bouton + .bouton {
  margin-left: 0.4em;
}

.revisions {
  max-height: 20em;
  padding-left: 1.2em;
  overflow: auto;
}

.revisions li {
  margin-bottom: 0.3em;
}

.revisions .bouton {
  margin-left: 0.6em;
}

progress {
  margin-left: 1em;
}
</style>
