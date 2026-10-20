<script setup>
import { computed, onMounted, ref } from 'vue'
import { useToast } from 'primevue/usetoast'
import InputNumber from 'primevue/inputnumber'
import MultiSelect from 'primevue/multiselect'
import SelectButton from 'primevue/selectbutton'
import Tab from 'primevue/tab'
import TabList from 'primevue/tablist'
import TabPanel from 'primevue/tabpanel'
import TabPanels from 'primevue/tabpanels'
import Tabs from 'primevue/tabs'
import ToggleSwitch from 'primevue/toggleswitch'

import api from '@/core/api'
import { useChargement } from '@/core/chargement'
import { useConfirmeSuppression } from '@/core/confirmation'
import { deplaceDans } from '@/core/listes'
import BoutonsOrdre from '@/components/BoutonsOrdre.vue'
import ContenuMd from '@/components/ContenuMd.vue'
import EditeurHtml from '@/components/EditeurHtml.vue'
import EtatChargement from '@/components/EtatChargement.vue'

const confirmeSuppression = useConfirmeSuppression()
const toast = useToast()

// niveaux, dans l'ordre où les agents les parcourent ; un onglet par niveau
const NIVEAUX = [
  { valeur: 'nouvel_arrivant', libelle: 'Nouvel arrivant', onglet: 'Capsules nouveaux arrivants' },
  { valeur: 'agent', libelle: 'Agent', onglet: 'Capsules agents' }
]

const onglet = ref(NIVEAUX[0].valeur)

const capsules = ref([])
// {niveau: nombre de passages} (-1 : sans fin ; 0 : désactivé)
const cycles = ref({})
const { etat, charge } = useChargement()

const parNiveau = computed(() => Object.fromEntries(NIVEAUX.map(({ valeur }) => [
  valeur,
  capsules.value
    .filter((capsule) => capsule.niveau === valeur)
    .sort((a, b) => a.position - b.position || a.id - b.id)
])))

// groupes proposés : ceux de l'annuaire LDAP et ceux déjà utilisés
// ([{nom (en minuscules), libelle, membres}])
const groupes = ref([])
// faux si l'annuaire n'a pas pu être lu
const groupesLdap = ref(true)
const libelles = computed(() => Object.fromEntries(groupes.value.map((groupe) => [groupe.nom, groupe.libelle])))

function texteCycles (niveau) {
  const nb = cycles.value[niveau]
  if (nb === -1) return 'Chaque agent les voit en boucle, sans fin.'
  if (nb === 0) {
    return niveau === 'agent'
      ? 'Désactivées : personne ne les voit.'
      : 'Désactivées : les agents passent directement aux capsules « agent ».'
  }
  return nb === 1 ? 'Chaque agent les voit une fois.' : `Chaque agent les voit ${nb} fois de suite.`
}

// --- nombre de passages par niveau, enregistré dès qu'il change

// dernier nombre fini choisi, repris quand on quitte le mode « en boucle »
const derniersNb = ref({})
const minuteries = {}

function nbAffiche (niveau) {
  const nb = cycles.value[niveau]
  return nb === -1 ? (derniersNb.value[niveau] ?? 2) : nb
}

// `avant` : valeur enregistrée, remise si l'enregistrement échoue
async function enregistreCycles (niveau, nb, avant = cycles.value[niveau]) {
  cycles.value = { ...cycles.value, [niveau]: nb }
  try {
    cycles.value = (await api.put('/capsules/cycles', { [niveau]: nb })).data.cycles
  } catch (err) {
    cycles.value = { ...cycles.value, [niveau]: avant }
    toast.add({ severity: 'error', summary: "Le nombre de passages n'a pas pu être enregistré.", life: 6000 })
  }
}

// valeur enregistrée avant une saisie en cours, par niveau
const enregistres = {}

// saisie au clavier ou par les flèches : affichée tout de suite, enregistrée
// une fois la valeur stabilisée
function changeNb (niveau, nb) {
  nb = Math.max(0, nb ?? 0)
  if (!(niveau in enregistres)) enregistres[niveau] = cycles.value[niveau]
  derniersNb.value[niveau] = nb
  cycles.value = { ...cycles.value, [niveau]: nb }
  clearTimeout(minuteries[niveau])
  minuteries[niveau] = setTimeout(() => {
    const avant = enregistres[niveau]
    delete enregistres[niveau]
    enregistreCycles(niveau, nb, avant)
  }, 500)
}

function changeBoucle (niveau, boucle) {
  clearTimeout(minuteries[niveau])
  const avant = enregistres[niveau] ?? cycles.value[niveau]
  delete enregistres[niveau]
  enregistreCycles(niveau, boucle ? -1 : nbAffiche(niveau), avant)
}

async function chargeCapsules () {
  const { data } = await api.get('/capsules')
  capsules.value = data.capsules
  cycles.value = data.cycles
}

async function chargeGroupes () {
  try {
    const { data } = await api.get('/capsules/groupes')
    groupes.value = data.groupes
    groupesLdap.value = data.ldap
  } catch (err) {
    groupesLdap.value = false
  }
}

onMounted(() => Promise.all([charge(chargeCapsules), chargeGroupes()]))

// déplace une capsule d'un cran ; le niveau est alors renuméroté 1, 2, 3…
async function deplace (niveau, index, sens) {
  const ids = parNiveau.value[niveau].map((capsule) => capsule.id)
  deplaceDans(ids, index, sens)
  try {
    const { data } = await api.post('/capsules/ordre', { niveau, ids })
    capsules.value = capsules.value.filter((capsule) => capsule.niveau !== niveau).concat(data.capsules)
  } catch (err) {
    toast.add({ severity: 'error', summary: "L'ordre n'a pas pu être enregistré.", life: 6000 })
  }
}

function supprime (capsule) {
  confirmeSuppression(
    'Supprimer la capsule',
    `Supprimer définitivement la capsule « ${capsule.titre || 'sans titre'} » ?`,
    async () => {
      try {
        await api.delete('/capsules/' + capsule.id)
        capsules.value = capsules.value.filter((c) => c.id !== capsule.id)
        toast.add({ severity: 'success', summary: 'Capsule supprimée', life: 3000 })
      } catch (err) {
        toast.add({ severity: 'error', summary: "La capsule n'a pas pu être supprimée.", life: 6000 })
      }
    }
  )
}

// --- création / modification, dans une boîte de dialogue

const ouvert = ref(false)
const saisie = ref({})
const enCours = ref(false)
const message = ref('')

function ouvre (capsule = null, niveau = 'agent') {
  const derniere = parNiveau.value[niveau].at(-1)
  saisie.value = capsule
    ? { ...capsule, groupes: [...capsule.groupes] }
    : { id: null, niveau, position: derniere ? derniere.position + 1 : 1, titre: '', contenu: '', groupes: [], active: true }
  message.value = ''
  ouvert.value = true
}

async function enregistre () {
  enCours.value = true
  message.value = ''
  const { id, niveau, position, titre, contenu, groupes, active } = saisie.value
  const donnees = { niveau, position: position ?? 0, titre, contenu, groupes, active }
  try {
    const { data } = await (id ? api.put('/capsules/' + id, donnees) : api.post('/capsules', donnees))
    capsules.value = capsules.value.filter((c) => c.id !== data.id).concat(data)
    // la capsule a pu changer de niveau : on montre l'onglet où elle se trouve
    onglet.value = data.niveau
    ouvert.value = false
    toast.add({ severity: 'success', summary: id ? 'Capsule modifiée' : 'Capsule créée', life: 3000 })
  } catch (err) {
    message.value = err.response?.status === 400
      ? 'Saisie refusée : vérifiez le titre (255 caractères au plus) et les groupes.'
      : "L'enregistrement a échoué. Votre texte est conservé ici : réessayez."
  } finally {
    enCours.value = false
  }
}
</script>

<template>
  <section class="carte">
    <h1>Capsules informatives</h1>
    <p class="explication">
      Chaque agent connecté voit une capsule par jour au-dessus des brèves de l'accueil, dans l'ordre de
      chaque onglet : d'abord les capsules « nouvel arrivant », puis les capsules « agent ». Une capsule réservée à des groupes
      n'est vue que de leurs membres.
    </p>

    <EtatChargement :etat="etat" erreur="Les capsules n'ont pas pu être chargées. Réessayez dans un instant.">
      <Tabs v-model:value="onglet">
        <TabList>
          <Tab v-for="{ valeur, onglet: titre } in NIVEAUX" :key="valeur" :value="valeur">
            {{ titre }} <Tag severity="secondary" :value="parNiveau[valeur].length" rounded />
          </Tab>
        </TabList>
        <TabPanels>
          <TabPanel v-for="{ valeur } in NIVEAUX" :key="valeur" :value="valeur">
            <header class="entete-niveau">
              <div>
                <p class="discret">{{ parNiveau[valeur].length }} capsule{{ parNiveau[valeur].length > 1 ? 's' : '' }}. {{ texteCycles(valeur) }}</p>
              </div>
              <div class="cycles">
                <label :for="'cycles-' + valeur">Nombre de passages</label>
                <InputNumber
                  :model-value="nbAffiche(valeur)" :input-id="'cycles-' + valeur"
                  show-buttons :min="0" :max="1000" :use-grouping="false" :disabled="cycles[valeur] === -1"
                  @update:model-value="changeNb(valeur, $event)"
                />
                <ToggleSwitch
                  :model-value="cycles[valeur] === -1" :input-id="'boucle-' + valeur"
                  @update:model-value="changeBoucle(valeur, $event)"
                />
                <label :for="'boucle-' + valeur">En boucle</label>
              </div>
              <Button icon="pi pi-plus" label="Nouvelle capsule" @click="ouvre(null, valeur)" />
            </header>

            <Message v-if="!parNiveau[valeur].length" severity="info" :closable="false">Aucune capsule pour ce niveau.</Message>

            <ol class="liste">
              <li v-for="(capsule, index) in parNiveau[valeur]" :key="capsule.id" class="capsule" :class="{ inactive: !capsule.active }">
                <BoutonsOrdre
                  class="ordre" grand
                  :premier="index === 0" :dernier="index === parNiveau[valeur].length - 1"
                  @monter="deplace(valeur, index, -1)" @descendre="deplace(valeur, index, 1)"
                >
                  <span class="position" :title="'Position ' + capsule.position">{{ index + 1 }}</span>
                </BoutonsOrdre>
                <div class="corps">
                  <h3>{{ capsule.titre || 'Le saviez-vous ?' }}<span v-if="!capsule.titre" class="discret"> (sans titre)</span></h3>
                  <p class="etiquettes">
                    <Tag v-if="!capsule.active" severity="secondary" value="Inactive" />
                    <Tag v-for="groupe in capsule.groupes" :key="groupe" icon="pi pi-users" :value="libelles[groupe] || groupe" />
                    <span v-if="!capsule.groupes.length" class="discret">Visible de tous</span>
                  </p>
                  <ContenuMd class="apercu" :html="capsule.html" />
                </div>
                <div class="actions-capsule">
                  <Button v-tooltip.left="'Modifier'" icon="pi pi-pencil" text rounded severity="secondary" aria-label="Modifier" @click="ouvre(capsule)" />
                  <Button v-tooltip.left="'Supprimer'" icon="pi pi-trash" text rounded severity="danger" aria-label="Supprimer" @click="supprime(capsule)" />
                </div>
              </li>
            </ol>
          </TabPanel>
        </TabPanels>
      </Tabs>
    </EtatChargement>
  </section>

  <Dialog
    v-model:visible="ouvert"
    modal
    :header="saisie.id ? 'Modifier la capsule' : 'Nouvelle capsule'"
    class="dialogue-large dialogue-capsule"
  >
    <form id="form-capsule" class="formulaire" @submit.prevent="enregistre">
      <div class="champ">
        <label id="libelle-niveau">Type de capsule</label>
        <SelectButton
          v-model="saisie.niveau" :options="NIVEAUX" option-label="libelle" option-value="valeur"
          :allow-empty="false" aria-labelledby="libelle-niveau"
        />
      </div>

      <div class="ligne">
        <div class="champ">
          <label for="capsule-position">Position</label>
          <InputNumber v-model="saisie.position" input-id="capsule-position" show-buttons :use-grouping="false" />
        </div>
        <div class="champ">
          <label for="capsule-active">Active</label>
          <ToggleSwitch v-model="saisie.active" input-id="capsule-active" />
        </div>
      </div>

      <div class="champ">
        <label for="capsule-titre">Titre <span class="discret">(facultatif : « Le saviez-vous ? » par défaut)</span></label>
        <InputText id="capsule-titre" v-model="saisie.titre" maxlength="255" fluid />
      </div>

      <div class="champ">
        <label for="capsule-groupes">Groupes <span class="discret">(vide : visible de tous)</span></label>
        <MultiSelect
          v-model="saisie.groupes" input-id="capsule-groupes" fluid
          :options="groupes" option-label="libelle" option-value="nom"
          display="chip" filter filter-placeholder="Filtrer les groupes"
          placeholder="Visible de tous" :max-selected-labels="10"
          empty-filter-message="Aucun groupe ne correspond" empty-message="Aucun groupe disponible"
        >
          <template #option="{ option }">
            <span>{{ option.libelle }}</span>
            <span v-if="option.membres !== null" class="discret membres">{{ option.membres }} membre{{ option.membres > 1 ? 's' : '' }}</span>
          </template>
        </MultiSelect>
        <Message v-if="!groupesLdap" severity="warn" :closable="false" size="small">
          L'annuaire LDAP n'a pas pu être lu : seuls les groupes déjà utilisés sont proposés.
        </Message>
      </div>

      <div class="champ">
        <label id="libelle-capsule-contenu">Texte</label>
        <EditeurHtml id="capsule-contenu" v-model="saisie.contenu" libelle-par="libelle-capsule-contenu" />
      </div>

      <Message v-if="message" severity="error" :closable="false">{{ message }}</Message>
    </form>

    <template #footer>
      <Button severity="secondary" outlined label="Annuler" @click="ouvert = false" />
      <Button type="submit" form="form-capsule" label="Enregistrer" icon="pi pi-check" :loading="enCours" />
    </template>
  </Dialog>
</template>

<style scoped>
.explication {
  font-size: 1.1rem;
}

/* onglets dessinés comme des intercalaires : celui qui est ouvert est blanc,
   surligné en orange et se raccorde au panneau ; les autres sont grisés */
:deep(.p-tablist-tab-list) {
  gap: 0.4rem;
  border-bottom: 2px solid var(--orange-pnc);
}

:deep(.p-tablist-active-bar) {
  display: none;
}

:deep(.p-tab) {
  display: flex;
  gap: 0.6rem;
  align-items: center;
  margin-bottom: -2px;
  padding: 0.8rem 1.4rem;
  border: 1px solid var(--p-content-border-color);
  border-bottom: 2px solid var(--orange-pnc);
  border-radius: 8px 8px 0 0;
  background: var(--p-surface-100);
  color: var(--p-text-muted-color);
  font-size: 1.15rem;
  font-weight: 600;
}

:deep(.p-tab:not(.p-tab-active):hover) {
  background: var(--p-surface-200);
  color: var(--p-text-color);
}

:deep(.p-tab.p-tab-active) {
  border-color: var(--orange-pnc);
  border-top-width: 4px;
  border-bottom-color: var(--p-content-background);
  background: var(--p-content-background);
  color: var(--p-text-color);
}

/* le panneau a déjà sa marge, la carte autour aussi */
:deep(.p-tabpanels) {
  padding: 1rem 0 0;
}

.entete-niveau {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 0.6rem;
  border-bottom: 1px solid var(--p-content-border-color);
}

.cycles {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  align-items: center;
  font-size: 1.1rem;
}

.cycles :deep(.p-inputnumber-input) {
  width: 7rem;
  font-size: inherit;
}

.entete-niveau .discret {
  margin: 0;
  font-size: 1.05rem;
}

.liste {
  margin: 0;
  padding: 0;
  list-style: none;
}

.capsule {
  display: flex;
  gap: 1rem;
  align-items: flex-start;
  padding: 1rem 0;
  border-bottom: 1px solid var(--p-content-border-color);
}

.capsule.inactive .corps {
  opacity: 0.55;
}

.ordre {
  flex-direction: column;
}

.position {
  font-size: 1.3rem;
  font-weight: bold;
}

.corps {
  flex: 1;
  min-width: 0;
}

.corps h3 {
  margin: 0 0 0.4rem;
  font-size: 1.2rem;
}

.etiquettes {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  align-items: center;
  margin: 0 0 0.5rem;
}

.apercu {
  font-size: 1.05rem;
}

.apercu :deep(p:last-child) {
  margin-bottom: 0;
}

.actions-capsule {
  display: flex;
  flex-shrink: 0;
}

.formulaire {
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
}

/* l'espacement vient du gap de .formulaire */
.champ {
  margin-bottom: 0;
}

.ligne {
  display: flex;
  flex-wrap: wrap;
  gap: 2rem;
}

.membres {
  margin-left: auto;
  padding-left: 1rem;
}

@media (max-width: 600px) {
  .capsule {
    flex-wrap: wrap;
  }
  .ordre {
    flex-direction: row;
  }
}
</style>

<style>
/* l'éditeur a besoin de plus de place que les autres boîtes de dialogue */
.p-dialog.dialogue-large.dialogue-capsule {
  width: min(64rem, calc(100vw - 2rem));
}
</style>
