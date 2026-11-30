<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useNotification } from '@/core/notification'

import api from '@/core/api'
import { useChargement } from '@/core/chargement'
import { useConfirmeSuppression } from '@/core/confirmation'
import { formatJourHeure } from '@/core/dates'
import { titreOnglet } from '@/core/onglet'
import { ECHEC_ENREGISTREMENT } from '@/core/texte'
import { adressePage } from './pages'
import FichiersModale from './FichiersModale.vue'
import BoutonDepliant from '@/components/BoutonDepliant.vue'
import EditeurHtml from '@/components/EditeurHtml.vue'
import EtatChargement from '@/components/EtatChargement.vue'

const props = defineProps({
  // absent : création d'une page dont le nom est saisi dans le formulaire
  slug: { type: String, default: '' }
})

// mêmes règles que le back (modules/pages/routes.py)
const RE_SLUG = /^[A-Za-z0-9_-]{1,100}$/

const router = useRouter()
const confirmeSuppression = useConfirmeSuppression()
const { succes, erreur } = useNotification()

// 'absent' : la page n'existe pas encore, le formulaire sert à la créer
const { etat, charge } = useChargement()
const existe = ref(false)
const contenu = ref('')
const signaler = ref(true)
const fichiers = ref([])
const revisions = ref([])
const revisionChargee = ref(null)
const fichiersOuverts = ref(false)
const enCours = ref(false)
const editeur = ref(null)
const nouveauSlug = ref('')
// droit de suppression, décidé par le back (Page.supprimable_par)
const supprimable = ref(false)
// destination des boutons « Annuler »
const retour = computed(() => existe.value ? { name: 'page', params: { slug: props.slug } } : { name: 'accueil' })

watch(() => props.slug, async (slug) => {
  fichiersOuverts.value = false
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
  const slug = props.slug || nouveauSlug.value.trim()
  try {
    if (!props.slug) {
      const refus = await verifieNouveauSlug(slug)
      if (refus) return erreur(refus)
    }
    await api.put(adressePage(slug), {
      contenu: contenu.value,
      signaler: signaler.value
    })
    router.push({ name: 'page', params: { slug } })
  } catch (err) {
    erreur(err.response?.data?.err === 'invalid slug'
      ? "Ce nom de page n'est pas utilisable (lettres, chiffres, tirets et tirets bas uniquement)."
      : ECHEC_ENREGISTREMENT)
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
    erreur("Cette version n'a pas pu être chargée.")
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
        erreur('La suppression a échoué.')
      }
    }
  )
}

function insereFichier (fichier) {
  if (!editeur.value.insereFichier(fichier)) {
    erreur("Un lien vers un fichier ne peut pas être posé à cet endroit (bloc de code).")
  }
}
</script>

<template>
  <EtatChargement :etat="etat" erreur="La page n'a pas pu être chargée. Réessayez dans un instant.">
    <form class="edition page-edition" @submit.prevent="enregistre">
      <!-- boutons à droite de la fenêtre, hors de la carte, comme « Modifier la
           page » ; leur libellé se déplie au survol -->
      <div class="flottant">
        <div class="boutons">
          <BoutonDepliant type="submit" icone="pi pi-check" libelle="Enregistrer" :loading="enCours" />
          <BoutonDepliant
            icone="pi pi-times"
            libelle="Annuler"
            :to="retour"
          />
          <BoutonDepliant icone="pi pi-paperclip" libelle="Insérer un fichier" @click="fichiersOuverts = true" />
        </div>
      </div>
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

        <div class="actions">
          <Button type="submit" label="Enregistrer" icon="pi pi-check" size="large" :loading="enCours" />
          <Button
            as="router-link"
            severity="secondary"
            outlined
            label="Annuler"
            size="large"
            :to="retour"
          />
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
    </form>

    <FichiersModale
      v-model:visible="fichiersOuverts"
      v-model:fichiers="fichiers"
      :slug="slug"
      :existe="existe"
      @inserer="insereFichier"
    />
  </EtatChargement>
</template>

<style scoped>
/* même largeur que la page affichée (PageVue.vue) : place laissée à droite de
   la carte pour les boutons */
.saisie {
  margin-right: 4.5rem;
}

/* conteneur de hauteur nulle collé sous le menu : les boutons en sortent pour
   se placer contre le bord droit de la fenêtre (voir PageVue.vue) */
.flottant {
  position: sticky;
  top: calc(var(--hauteur-menu) + 0.75rem);
  z-index: 3;
  height: 0;
}

/* alignés à droite : le libellé déplié s'étend vers la gauche */
.boutons {
  position: absolute;
  top: 0;
  right: calc((100% - 100vw) / 2 + 1rem);
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  align-items: flex-end;
}

#nouveau-slug {
  max-width: 30rem;
}

section {
  margin-top: 2.5rem;
}

:deep(td.outils) {
  text-align: right;
  white-space: nowrap;
}

/* écran étroit : les boutons flottent en bas à droite, la saisie prend toute
   la largeur et garde de la place sous elle */
@media (max-width: 900px) {
  .page-edition {
    padding-bottom: 12rem;
  }
  .saisie {
    margin-right: 0;
  }
  .boutons {
    position: fixed;
    top: auto;
    right: 0.75rem;
    bottom: 0.75rem;
  }
}
</style>
