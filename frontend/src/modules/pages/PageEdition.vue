<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useNotification } from '@/core/notification'

import api, { messageEnvoi } from '@/core/api'
import { useChargement } from '@/core/chargement'
import { useConfirmeSuppression } from '@/core/confirmation'
import { formatJourHeure } from '@/core/dates'
import { titreOnglet } from '@/core/onglet'
import { ECHEC_ENREGISTREMENT } from '@/core/texte'
import { adressePage } from './pages'
import EditeurHtml from '@/components/EditeurHtml.vue'
import EtatChargement from '@/components/EtatChargement.vue'
import TeleversementFichier from '@/components/TeleversementFichier.vue'

const props = defineProps({
  // absent : création d'une page dont le nom est saisi dans le formulaire
  slug: { type: String, default: '' }
})

// mêmes règles que le back (modules/pages/routes.py)
const RE_SLUG = /^[A-Za-z0-9_-]{1,100}$/

const router = useRouter()
const confirmeSuppression = useConfirmeSuppression()
const { succes } = useNotification()

// 'absent' : la page n'existe pas encore, le formulaire sert à la créer
const { etat, charge } = useChargement()
const existe = ref(false)
const contenu = ref('')
const signaler = ref(true)
const fichiers = ref([])
const revisions = ref([])
const revisionChargee = ref(null)
const message = ref('')
const enCours = ref(false)
const editeur = ref(null)
const nouveauSlug = ref('')
// droit de suppression, décidé par le back (Page.supprimable_par)
const supprimable = ref(false)

watch(() => props.slug, async (slug) => {
  message.value = ''
  revisionChargee.value = null
  existe.value = false
  supprimable.value = false
  nouveauSlug.value = ''
  contenu.value = ''
  fichiers.value = []
  revisions.value = []
  if (!slug) {
    etat.value = 'ok'
    titreOnglet('Nouvelle page')
    return
  }
  await charge(async () => {
    const [{ data }, { data: anciennes }, { data: droits }] = await Promise.all([
      api.get(adressePage(slug)),
      api.get(adressePage(slug, '/revisions')),
      api.get(adressePage(slug, '/droits'))
    ])
    existe.value = true
    supprimable.value = droits.supprimable
    contenu.value = data.contenu
    fichiers.value = data.fichiers
    revisions.value = anciennes
  }, { absent: true })
  titreOnglet('Édition de ' + slug)
}, { immediate: true })

// en création, refuse un nom invalide ou déjà pris (le PUT écraserait la page)
async function verifieNouveauSlug (slug) {
  if (!RE_SLUG.test(slug)) {
    return "Ce nom de page n'est pas utilisable (lettres, chiffres, tirets et tirets bas uniquement)."
  }
  try {
    await api.get(adressePage(slug))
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
    await api.put(adressePage(slug), {
      contenu: contenu.value,
      signaler: signaler.value
    })
    router.push({ name: 'page', params: { slug } })
  } catch (err) {
    message.value = err.response?.data?.err === 'invalid slug'
      ? "Ce nom de page n'est pas utilisable (lettres, chiffres, tirets et tirets bas uniquement)."
      : ECHEC_ENREGISTREMENT
  } finally {
    enCours.value = false
  }
}

async function chargeRevision (revision) {
  try {
    const { data } = await api.get(adressePage(props.slug, '/revisions/' + revision.id))
    contenu.value = data.contenu
    revisionChargee.value = revision
    succes('Version chargée', {
      detail: `Version du ${formatJourHeure(revision.date)} chargée dans l'éditeur`,
      styleClass: 'notification-grande'
    })
  } catch (err) {
    message.value = "Cette version n'a pas pu être chargée."
  }
}

function supprimePage () {
  confirmeSuppression(
    'Supprimer la page',
    `Supprimer définitivement la page « ${props.slug} », ses anciennes versions et ses fichiers ?`,
    async () => {
      try {
        await api.delete(adressePage(props.slug))
        succes('Page supprimée')
        router.push({ name: 'accueil' })
      } catch (err) {
        message.value = 'La suppression a échoué.'
      }
    }
  )
}

// appelés par TeleversementFichier
function fichierEnvoye (data) {
  message.value = ''
  fichiers.value = [...fichiers.value.filter((f) => f.id !== data.id), data]
    .sort((a, b) => a.nom.localeCompare(b.nom))
}

function echecEnvoi (err) {
  message.value = messageEnvoi(err)
}

function supprimeFichier (fichier) {
  confirmeSuppression(
    'Supprimer le fichier',
    `Supprimer le fichier « ${fichier.nom} » ? Les liens vers ce fichier ne fonctionneront plus.`,
    async () => {
      try {
        await api.delete(adressePage(props.slug, '/fichiers/' + fichier.id))
        fichiers.value = fichiers.value.filter((f) => f.id !== fichier.id)
      } catch (err) {
        message.value = "Le fichier n'a pas pu être supprimé."
      }
    }
  )
}
</script>

<template>
  <EtatChargement :etat="etat" erreur="La page n'a pas pu être chargée. Réessayez dans un instant.">
    <form class="edition page-edition" @submit.prevent="enregistre">
      <div class="saisie carte">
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
            adresse-images="/pages/images"
          />
          <small class="discret">Le premier titre du texte donne son titre à la page.</small>
        </div>

        <div class="case">
          <Checkbox v-model="signaler" input-id="signaler" binary />
          <label for="signaler">Signaler la modification dans les dernières mises à jour</label>
        </div>

        <section v-if="revisions.length">
          <h2 class="titre-section"><i class="pi pi-history" aria-hidden="true" /> Versions précédentes ({{ revisions.length }})</h2>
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

        <div v-if="existe && supprimable" class="actions">
          <Button
            class="a-droite"
            label="Supprimer la page"
            icon="pi pi-trash"
            severity="danger"
            outlined
            @click="supprimePage"
          />
        </div>
      </div>

      <!-- colonne de droite, qui reste visible au défilement -->
      <aside class="colonne">
        <div class="carte encart">
          <div class="actions boutons">
            <Button type="submit" label="Enregistrer" icon="pi pi-check" size="large" :loading="enCours" />
            <Button
              as="router-link"
              severity="secondary" outlined
              label="Annuler"
              size="large"
              :to="existe ? { name: 'page', params: { slug } } : { name: 'accueil' }"
            />
          </div>
          <Message v-if="message" severity="error" :closable="false">{{ message }}</Message>
        </div>

        <section class="carte encart encart-fichiers">
          <h2><i class="pi pi-paperclip" aria-hidden="true" /> Fichiers</h2>
          <p v-if="!existe" class="discret">Enregistrez d'abord la page pour pouvoir y joindre des fichiers.</p>
          <template v-else>
            <ul v-if="fichiers.length" class="fichiers">
              <li v-for="fichier in fichiers" :key="fichier.id">
                <a :href="fichier.url" target="_blank" rel="noopener">{{ fichier.nom }}</a>
                <Button
                  v-tooltip.left="'Insérer dans le texte, à l\'endroit du curseur : l\'image ou la vidéo, sinon un lien vers le fichier'"
                  icon="pi pi-file-import"
                  severity="secondary"
                  text
                  rounded
                  size="small"
                  aria-label="Insérer dans le texte"
                  @click="editeur.insereFichier(fichier)"
                />
                <Button
                  v-tooltip.left="'Supprimer'"
                  icon="pi pi-trash"
                  severity="danger"
                  text
                  rounded
                  size="small"
                  aria-label="Supprimer"
                  @click="supprimeFichier(fichier)"
                />
              </li>
            </ul>
            <p v-else class="discret">Aucun fichier joint.</p>
            <TeleversementFichier
              class="televersement"
              :adresse="adressePage(slug, '/fichiers')"
              @envoye="fichierEnvoye"
              @echec="echecEnvoi"
            />
          </template>
        </section>
      </aside>
    </form>
  </EtatChargement>
</template>

<style scoped>
.page-edition {
  display: flex;
  gap: 1.5rem;
  align-items: flex-start;
}

.saisie {
  flex: 1;
  min-width: 0;
}

.colonne {
  position: sticky;
  top: calc(var(--hauteur-menu) + 1rem);
  display: flex;
  flex-direction: column;
  gap: 1rem;
  width: 26rem;
  max-height: calc(100vh - var(--hauteur-menu) - 2rem);
}

.boutons {
  margin-top: 0;
}

.boutons > * {
  flex: 1;
}

.encart .p-message {
  margin-bottom: 0;
}

/* seule la liste défile quand les fichiers dépassent la hauteur de l'écran */
.encart-fichiers {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.encart-fichiers h2 {
  margin: 0 0 0.6rem;
  font-size: 1.05rem;
}

.fichiers {
  min-height: 4rem;
  margin: 0;
  padding: 0;
  overflow-y: auto;
  list-style: none;
}

.fichiers li {
  display: flex;
  align-items: center;
  padding: 0.2rem 0;
  border-bottom: 1px solid var(--p-content-border-color);
}

.fichiers a {
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
}

/* marges latérales réduites : le conteneur (pleine largeur) en laisse 1,5rem
   à gauche et aucune à droite */
@media (min-width: 901px) {
  .page-edition {
    margin: 0 0.75rem 0 -0.75rem;
  }
}

#nouveau-slug {
  max-width: 30rem;
}

section:not(.encart) {
  margin-top: 2.5rem;
}

:deep(td.outils) {
  text-align: right;
  white-space: nowrap;
}

.televersement {
  margin-top: 1rem;
}

/* écran étroit : la colonne passe au-dessus de la saisie et défile avec elle */
@media (max-width: 900px) {
  .page-edition {
    flex-direction: column;
    align-items: stretch;
  }
  .colonne {
    position: static;
    order: -1;
    width: auto;
    max-height: none;
  }
  .fichiers {
    max-height: 15rem;
  }
}
</style>
