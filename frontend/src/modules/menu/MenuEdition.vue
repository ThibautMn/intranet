<script setup>
import { computed, onMounted, ref } from 'vue'
import { useToast } from 'primevue/usetoast'

import api from '@/core/api'
import { useChargement } from '@/core/chargement'
import { useAuthStore } from '@/store/auth'
import { BANDE_PERSONNELLE, bandesAccueil, useMenuStore } from '@/store/menu'
import BandeApplications from '@/components/BandeApplications.vue'
import ChoixGroupes from '@/components/ChoixGroupes.vue'
import EtatChargement from '@/components/EtatChargement.vue'
import Onglets from '@/components/Onglets.vue'
import BannieresEdition from '@/modules/bannieres/BannieresEdition.vue'
import MenuApplications from './MenuApplications.vue'
import MenuColonne from './MenuColonne.vue'

// Ouvert à tout utilisateur connecté, qui y modifie ses liens personnels ; les
// administrateurs y modifient aussi les bandes communes de l'accueil, les applications
// par défaut (ajoutées une fois aux liens personnels des utilisateurs concernés) et le
// menu principal. Tous y gèrent aussi les bannières du bandeau (enregistrées au fil
// de l'eau, sans le bouton « Enregistrer »).
const auth = useAuthStore()
const menuStore = useMenuStore()
const toast = useToast()

// un onglet par bande commune (administrateurs), un pour les liens personnels, un pour
// les applications par défaut et un pour le menu complet (administrateurs), un pour les
// bannières
const onglets = computed(() => [
  ...(auth.estAdmin ? bandes.value : []).map((bande) => ({
    valeur: `bande-${bande.label}`, libelle: bande.label, icone: bande.icone, nombre: bande.liens.length, bande
  })),
  {
    valeur: 'personnel', libelle: BANDE_PERSONNELLE.label, icone: BANDE_PERSONNELLE.icone,
    nombre: personnel.value.length, personnel: true
  },
  ...(auth.estAdmin
    ? [
        { valeur: 'defauts', libelle: 'Applications par défaut', icone: 'ti ti-users-group', nombre: defauts.value.length, defauts: true },
        { valeur: 'menu', libelle: 'Menu complet', icone: 'pi pi-sitemap', menu: true }
      ]
    : []),
  { valeur: 'bannieres', libelle: 'Bannières', icone: 'pi pi-image', bannieres: true }
])

// onglet ouvert : celui des bannières, enregistrées au fil de l'eau, n'a pas de
// bouton « Enregistrer »
const ongletOuvert = ref()

// copies de travail : le menu principal, les bandes communes de l'accueil (enregistrées
// à part, dans le menu « accueil »), les liens personnels et les applications par défaut
// (liens avec id et groupes) ; ce qui est affiché ne change qu'à l'enregistrement
const elements = ref([])
const bandes = ref([])
const personnel = ref([])
const defauts = ref([])
// groupes proposés pour les applications par défaut ([{nom (en minuscules), libelle, membres}])
const groupes = ref([])
// faux si l'annuaire n'a pas pu être lu
const groupesLdap = ref(true)
const { etat, charge } = useChargement()
const message = ref('')
const enCours = ref(false)
// états enregistrés, pour signaler les modifications en attente
const reference = ref('[]')
const referenceBandes = ref('[]')
const referencePersonnel = ref('[]')
const referenceDefauts = ref('[]')
// faux tant que le menu « accueil » n'a jamais été enregistré : les bandes reprennent
// alors les groupes du menu principal, et le premier enregistrement les en détache
const bandesEnregistrees = ref(false)
const principalModifie = computed(() => JSON.stringify(elements.value) !== reference.value)
const bandesModifiees = computed(() => JSON.stringify(bandes.value) !== referenceBandes.value)
const personnelModifie = computed(() => JSON.stringify(personnel.value) !== referencePersonnel.value)
const defautsModifies = computed(() => JSON.stringify(defauts.value) !== referenceDefauts.value)
const modifie = computed(() =>
  principalModifie.value || bandesModifiees.value || personnelModifie.value || defautsModifies.value)
// heure du dernier enregistrement réussi
const enregistreA = ref(null)

function copie (valeur) {
  return JSON.parse(JSON.stringify(valeur))
}

function prend (contenu) {
  elements.value = contenu
  reference.value = JSON.stringify(contenu)
}

function prendBandes (accueil, principal) {
  bandes.value = copie(bandesAccueil(accueil, principal))
  referenceBandes.value = JSON.stringify(bandes.value)
  bandesEnregistrees.value = accueil.length > 0
}

function prendPersonnel (liens) {
  personnel.value = copie(liens)
  referencePersonnel.value = JSON.stringify(personnel.value)
}

function prendDefauts (liste) {
  defauts.value = copie(liste)
  referenceDefauts.value = JSON.stringify(defauts.value)
}

async function chargeGroupes () {
  try {
    const { data } = await api.get('/menu/groupes')
    groupes.value = data.groupes
    groupesLdap.value = data.ldap
  } catch (err) {
    groupesLdap.value = false
  }
}

onMounted(() => charge(async () => {
  if (auth.estAdmin) {
    chargeGroupes()
    const [principal, accueil, perso, defaut] = await Promise.all([
      api.get('/menu/principal'), api.get('/menu/accueil'), api.get('/menu/personnel'), api.get('/menu/defauts')
    ])
    prend(principal.data)
    prendBandes(accueil.data, principal.data)
    prendPersonnel(perso.data)
    prendDefauts(defaut.data)
  } else {
    prendPersonnel((await api.get('/menu/personnel')).data)
  }
}))

async function enregistre () {
  enCours.value = true
  message.value = ''
  try {
    if (auth.estAdmin) {
      if (principalModifie.value) {
        await menuStore.enregistre(elements.value)
        // on reprend ce que le serveur a réellement enregistré
        prend(copie(menuStore.elements))
      }
      if (bandesModifiees.value || !bandesEnregistrees.value) {
        await menuStore.enregistreAccueil(bandes.value)
        prendBandes(menuStore.accueil, [])
      }
    }
    if (personnelModifie.value) {
      await menuStore.enregistrePersonnel(personnel.value)
      prendPersonnel(menuStore.personnel)
    }
    if (auth.estAdmin && defautsModifies.value) {
      prendDefauts((await api.put('/menu/defauts', defauts.value)).data)
      // une application ajoutée concerne peut-être l'administrateur lui-même
      try {
        const { data } = await api.get('/menu/personnel')
        menuStore.personnel = data
        prendPersonnel(data)
      } catch (err) {
        // ses liens seront relus à sa prochaine visite
      }
    }
    enregistreA.value = new Date().toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })
    toast.add({ severity: 'success', summary: 'Menu enregistré', detail: 'Les modifications sont en ligne.', life: 5000 })
  } catch (err) {
    message.value = "Le menu n'a pas pu être enregistré. Vos modifications sont conservées ici : réessayez."
  } finally {
    enCours.value = false
  }
}
</script>

<template>
  <EtatChargement :etat="etat" erreur="Le menu n'a pas pu être chargé.">
    <form class="edition carte" @submit.prevent="enregistre">
      <h1>Modifier le menu</h1>

      <Onglets v-model="ongletOuvert" :onglets="onglets">
        <template #default="{ onglet }">
          <template v-if="onglet.bande">
            <p class="discret">
              Liens affichés à gauche de l'accueil pour tout le monde, avec leur icône et une courte description.
              Ils sont indépendants du menu complet : les modifier ici ne change pas le menu principal.
            </p>
            <Message v-if="!bandesEnregistrees" severity="info" :closable="false">
              Ces liens sont repris pour l'instant du groupe « {{ onglet.bande.label }} » du menu complet ;
              ils en seront détachés au prochain enregistrement.
            </Message>
            <div class="encart-contenu">
              <div class="encart-edition">
                <MenuApplications v-model="onglet.bande.liens" />
              </div>
              <div class="encart-apercu">
                <h3>Aperçu</h3>
                <BandeApplications
                  :titre="onglet.bande.label" :icone="onglet.bande.icone" :liens="onglet.bande.liens" apercu
                />
              </div>
            </div>
          </template>

          <template v-else-if="onglet.personnel">
            <p class="discret">
              Vos raccourcis, affichés à gauche de l'accueil quand vous êtes connecté :
              vous seul les voyez.
            </p>
            <div class="encart-contenu">
              <div class="encart-edition">
                <MenuApplications v-model="personnel" />
              </div>
              <div class="encart-apercu">
                <h3>Aperçu</h3>
                <BandeApplications
                  :titre="BANDE_PERSONNELLE.label" :icone="BANDE_PERSONNELLE.icone" :liens="personnel" apercu
                />
              </div>
            </div>
          </template>

          <template v-else-if="onglet.defauts">
            <p class="discret">
              Chaque application ajoutée ici est ajoutée une fois aux « {{ BANDE_PERSONNELLE.label }} » des utilisateurs
              concernés, à leur prochaine visite : tout le monde si aucun groupe n'est choisi, sinon les membres de l'un
              des groupes. Chacun peut ensuite la retirer de ses liens. La modifier ou la supprimer ici ne change pas
              les liens déjà ajoutés.
            </p>
            <Message v-if="!groupesLdap" severity="warn" :closable="false" size="small">
              L'annuaire LDAP n'a pas pu être lu : seuls les groupes déjà utilisés sont proposés.
            </Message>
            <MenuApplications v-model="defauts" :nouveau="{ groupes: [] }" :desactivable="false">
              <template #supplement="{ lien }">
                <ChoixGroupes
                  v-model="lien.groupes" class="groupes" :groupes="groupes" size="small"
                  placeholder="Tout le monde" aria-label="Groupes concernés"
                />
              </template>
            </MenuApplications>
          </template>

          <template v-else-if="onglet.menu">
            <p class="discret">
              Un groupe de premier niveau ouvre un panneau ; ses colonnes contiennent des groupes (les titres orange),
              dont les colonnes contiennent les liens.
            </p>
            <MenuColonne v-model="elements" />
          </template>

          <BannieresEdition v-else-if="onglet.bannieres" />
        </template>
      </Onglets>

      <Message v-if="message" severity="error" :closable="false">{{ message }}</Message>

      <div v-if="ongletOuvert === 'bannieres'" class="actions barre">
        <span class="statut automatique" role="status">
          <i class="pi pi-info-circle" aria-hidden="true" /> L'enregistrement des bannières est automatique
        </span>
      </div>
      <div v-else class="actions barre">
        <Button type="submit" label="Enregistrer" icon="pi pi-check" :loading="enCours" :disabled="!modifie" />
        <Button as="router-link" severity="secondary" outlined label="Fermer" :to="{ name: 'accueil' }" />
        <span v-if="modifie" class="statut a-enregistrer" role="status">
          <i class="pi pi-pencil" aria-hidden="true" /> Modifications non enregistrées
        </span>
        <span v-else-if="enregistreA" class="statut enregistre" role="status">
          <i class="pi pi-check-circle" aria-hidden="true" /> Modifications enregistrées à {{ enregistreA }}
        </span>
      </div>
    </form>
  </EtatChargement>
</template>

<style scoped>
/* toujours visible en bas de l'écran */
.barre {
  position: sticky;
  bottom: 0;
  z-index: 2;
  margin: 1.2rem -2rem -1.5rem;
  padding: 0.8rem 2rem;
  border-top: 1px solid var(--p-content-border-color);
  border-radius: 0 0 10px 10px;
  background-color: var(--p-content-background);
  box-shadow: 0 -4px 12px rgba(15, 23, 42, 0.06);
}

.statut {
  display: inline-flex;
  gap: 0.4rem;
  align-items: center;
  padding: 0.35rem 0.8rem;
  border-radius: 6px;
  font-weight: 600;
}

.statut.a-enregistrer {
  background-color: var(--p-primary-50);
  color: var(--p-primary-700);
}

.statut.automatique {
  padding-left: 0;
  color: var(--p-text-muted-color);
}

.statut.enregistre {
  background-color: var(--p-green-50);
  color: var(--p-green-700);
}

.encart-contenu {
  display: flex;
  gap: 1.5rem;
  align-items: flex-start;
}

.encart-edition {
  flex: 1;
  min-width: 0;
}

.encart-apercu {
  position: sticky;
  top: calc(var(--hauteur-menu) + 1rem);
  flex: 0 0 26rem;
}

.encart-apercu h3 {
  margin: 0 0 0.4rem;
  color: var(--p-text-muted-color);
  font-size: 0.95rem;
}

@media (max-width: 1200px) {
  .encart-apercu {
    display: none;
  }
}

@media (max-width: 900px) {
  .barre {
    margin: 1.2rem -1.1rem -1rem;
    padding: 0.8rem 1.1rem;
  }
}
</style>
