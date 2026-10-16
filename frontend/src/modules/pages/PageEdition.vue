<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useConfirm } from 'primevue/useconfirm'
import { useToast } from 'primevue/usetoast'

import api from '@/core/api'
import { formatJourHeure } from '@/core/dates'
import { useAuthStore } from '@/store/auth'
import EditeurHtml from '@/components/EditeurHtml.vue'

const props = defineProps({
  // absent : création d'une page dont le nom est saisi dans le formulaire
  slug: { type: String, default: '' }
})

// mêmes règles que le back (modules/pages/routes.py)
const RE_SLUG = /^[A-Za-z0-9_-]{1,100}$/

const auth = useAuthStore()
const router = useRouter()
const confirm = useConfirm()
const toast = useToast()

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
const editeur = ref(null)
const televerseur = ref(null)
const nouveauSlug = ref('')
// même règle que le back (Page.supprimable_par) : administrateur, ou auteur
// de la création si personne d'autre n'a modifié la page
const supprimable = ref(false)

watch(() => props.slug, async (slug) => {
  etat.value = 'charge'
  message.value = ''
  revisionChargee.value = null
  if (!slug) {
    existe.value = false
    supprimable.value = false
    nouveauSlug.value = ''
    contenu.value = ''
    fichiers.value = []
    revisions.value = []
    etat.value = 'ok'
    document.title = 'Nouvelle page — Intranet'
    return
  }
  try {
    const { data } = await api.get('/pages/' + encodeURIComponent(slug))
    existe.value = true
    supprimable.value = auth.estAdmin || (
      data.auteur_creation === auth.user?.name && !data.modifiee_par_autres)
    contenu.value = data.contenu
    fichiers.value = data.fichiers
    revisions.value = (await api.get(`/pages/${encodeURIComponent(slug)}/revisions`)).data
    etat.value = 'ok'
  } catch (err) {
    if (err.response?.status === 404) {
      existe.value = false
      supprimable.value = false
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

// en création, refuse un nom invalide ou déjà pris (le PUT écraserait la page)
async function verifieNouveauSlug (slug) {
  if (!RE_SLUG.test(slug)) {
    return "Ce nom de page n'est pas utilisable (lettres, chiffres, tirets et tirets bas uniquement)."
  }
  try {
    await api.get('/pages/' + encodeURIComponent(slug))
    return `Une page « ${slug} » existe déjà : choisissez un autre nom.`
  } catch (err) {
    if (err.response?.status === 404) return ''
    throw err
  }
}

async function enregistre () {
  enCours.value = true
  message.value = ''
  const slug = props.slug || nouveauSlug.value.trim()
  try {
    if (!props.slug) {
      message.value = await verifieNouveauSlug(slug)
      if (message.value) return
    }
    await api.put('/pages/' + encodeURIComponent(slug), {
      contenu: contenu.value,
      signaler: signaler.value
    })
    router.push({ name: 'page', params: { slug } })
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
    toast.add({
      severity: 'success',
      summary: 'Version chargée',
      detail: `Version du ${formatJourHeure(revision.date)} chargée dans l'éditeur`,
      styleClass: 'notification-grande',
      life: 3000
    })
  } catch (err) {
    message.value = "Cette version n'a pas pu être chargée."
  }
}

// demande de confirmation avant une suppression
function confirmeSuppression (header, texte, accept) {
  confirm.require({
    header,
    message: texte,
    icon: 'pi pi-exclamation-triangle',
    acceptProps: { label: 'Supprimer', severity: 'danger' },
    rejectProps: { label: 'Annuler', severity: 'secondary', text: true },
    accept
  })
}

function supprimePage () {
  confirmeSuppression(
    'Supprimer la page',
    `Supprimer définitivement la page « ${props.slug} », ses anciennes versions et ses fichiers ?`,
    async () => {
      try {
        await api.delete('/pages/' + encodeURIComponent(props.slug))
        toast.add({ severity: 'success', summary: 'Page supprimée', life: 3000 })
        router.push({ name: 'accueil' })
      } catch (err) {
        message.value = 'La suppression a échoué.'
      }
    }
  )
}

// image insérée dans le texte depuis l'éditeur : envoyée dans le dossier
// d'images des pages (possible avant la création de la page, contrairement
// aux fichiers joints)
async function televerseImage (fichier) {
  const donnees = new FormData()
  donnees.append('fichier', fichier)
  const { data } = await api.post('/pages/images', donnees)
  return data.url
}

// appelé par le composant FileUpload dès qu'un fichier est choisi
async function televerse (event) {
  const fichier = event.files[0]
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
    televerseur.value?.clear()
  }
}

function supprimeFichier (fichier) {
  confirmeSuppression(
    'Supprimer le fichier',
    `Supprimer le fichier « ${fichier.nom} » ? Les liens vers ce fichier ne fonctionneront plus.`,
    async () => {
      try {
        await api.delete(`/pages/${encodeURIComponent(props.slug)}/fichiers/${fichier.id}`)
        fichiers.value = fichiers.value.filter((f) => f.id !== fichier.id)
      } catch (err) {
        message.value = "Le fichier n'a pas pu être supprimé."
      }
    }
  )
}
</script>

<template>
  <Message v-if="etat === 'erreur'" severity="error" :closable="false">
    La page n'a pas pu être chargée. Réessayez dans un instant.
  </Message>

  <div v-else-if="etat === 'charge'" class="chargement">
    <ProgressSpinner aria-label="Chargement" />
  </div>

  <form v-else-if="etat === 'ok'" class="edition carte" @submit.prevent="enregistre">
    <h1 v-if="slug">{{ existe ? 'Modifier' : 'Créer' }} la page « {{ slug }} »</h1>
    <h1 v-else>Créer une page</h1>

    <Message v-if="revisionChargee" severity="info" :closable="false">
      Le texte ci-dessous est la version du {{ formatJourHeure(revisionChargee.date) }}.
      Enregistrez pour la rétablir ; la version actuelle sera conservée dans l'historique.
    </Message>

    <div v-if="!slug" class="champ">
      <label for="nouveau-slug">Nom de la page</label>
      <InputText id="nouveau-slug" v-model="nouveauSlug" placeholder="ex. : ma_page_super_interessante" required autofocus />
      <small class="discret">
        Il forme l'adresse de la page (/<strong>{{ nouveauSlug.trim() || 'nom' }}</strong>) :
        lettres sans accent, chiffres, tirets et tirets bas uniquement.
      </small>
    </div>

    <div class="champ">
      <label id="libelle-contenu">Contenu</label>
      <EditeurHtml
        id="contenu"
        ref="editeur"
        v-model="contenu"
        libelle-par="libelle-contenu"
        :televerse-image="televerseImage"
      />
      <small class="discret">Le premier titre du texte donne son titre à la page.</small>
    </div>

    <div class="case">
      <Checkbox v-model="signaler" input-id="signaler" binary />
      <label for="signaler">Signaler la modification dans les dernières mises à jour</label>
    </div>

    <Message v-if="message" severity="error" :closable="false">{{ message }}</Message>

    <div class="actions">
      <Button type="submit" label="Enregistrer" icon="pi pi-check" size="large" :loading="enCours" />
      <Button
        as="router-link"
        severity="secondary" outlined
        label="Annuler"
        size="large"
        :to="existe ? { name: 'page', params: { slug } } : { name: 'accueil' }"
      />
      <Button
        v-if="existe && supprimable"
        class="a-droite"
        label="Supprimer la page"
        icon="pi pi-trash"
        severity="danger"
        outlined
        size="large"
        @click="supprimePage"
      />
    </div>

    <section>
      <h2><i class="pi pi-paperclip" aria-hidden="true" /> Fichiers</h2>
      <p v-if="!existe" class="discret">Enregistrez d'abord la page pour pouvoir y joindre des fichiers.</p>
      <template v-else>
        <DataTable v-if="fichiers.length" :value="fichiers" data-key="id" size="small" class="fichiers">
          <Column header="Fichier">
            <template #body="{ data }">
              <a :href="data.url" target="_blank" rel="noopener">{{ data.nom }}</a>
            </template>
          </Column>
          <Column class="outils">
            <template #body="{ data }">
              <Button
                v-tooltip.top="'À l\'endroit du curseur : l\'image ou la vidéo, sinon un lien vers le fichier'"
                label="Insérer dans le texte"
                icon="pi pi-file-import"
                severity="secondary"
                text
                size="small"
                @click="editeur.insereFichier(data)"
              />
              <Button
                v-tooltip.top="'Supprimer'"
                icon="pi pi-trash"
                severity="danger"
                text
                rounded
                size="small"
                aria-label="Supprimer"
                @click="supprimeFichier(data)"
              />
            </template>
          </Column>
        </DataTable>
        <p v-else class="discret">Aucun fichier joint.</p>
        <div class="televersement">
          <FileUpload
            ref="televerseur"
            mode="basic"
            name="fichier"
            choose-label="Ajouter un fichier"
            choose-icon="pi pi-upload"
            custom-upload
            auto
            :disabled="progression !== null"
            @uploader="televerse"
          />
          <ProgressBar v-if="progression !== null" :value="progression" />
        </div>
      </template>
    </section>

    <section v-if="revisions.length">
      <h2><i class="pi pi-history" aria-hidden="true" /> Versions précédentes ({{ revisions.length }})</h2>
      <DataTable :value="revisions" data-key="id" size="small" scrollable scroll-height="20rem">
        <Column header="Date">
          <template #body="{ data }">{{ formatJourHeure(data.date) }}</template>
        </Column>
        <Column field="auteur" header="Auteur" />
        <Column class="outils">
          <template #body="{ data }">
            <Button label="Charger dans l'éditeur" icon="pi pi-replay" severity="secondary" text size="small" @click="chargeRevision(data)" />
          </template>
        </Column>
      </DataTable>
    </section>
  </form>
</template>

<style scoped>
/* libellés et boutons agrandis, pour les yeux qui fatiguent */
.champ > label {
  font-size: 1.2rem;
}

#nouveau-slug {
  max-width: 30rem;
}

.actions .p-button-secondary {
  color: var(--p-text-color);
}

section {
  margin-top: 2.5rem;
}

h2 {
  padding-bottom: 0.4rem;
  border-bottom: 1px solid var(--p-content-border-color);
  font-size: 1.15rem;
}

h2 i {
  margin-right: 0.3rem;
  color: var(--orange-pnc);
}

:deep(td.outils) {
  text-align: right;
  white-space: nowrap;
}

.televersement {
  display: flex;
  gap: 1rem;
  align-items: center;
  margin-top: 1rem;
}

.televersement :deep(.p-progressbar) {
  flex: 1;
  max-width: 20rem;
}
</style>
