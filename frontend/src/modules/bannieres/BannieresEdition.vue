<script setup>
import { onMounted, ref } from 'vue'
import { useToast } from 'primevue/usetoast'
import Slider from 'primevue/slider'
import ToggleSwitch from 'primevue/toggleswitch'

import api, { envoieFichier } from '@/core/api'
import { useChargement } from '@/core/chargement'
import { useConfirmeSuppression } from '@/core/confirmation'
import EtatChargement from '@/components/EtatChargement.vue'
import { chargeBanniereDuJour } from './bannieres'

const confirmeSuppression = useConfirmeSuppression()
const toast = useToast()

// de la plus ancienne à la plus récente
const bannieres = ref([])
// id de la bannière affichée aujourd'hui
const duJour = ref(null)
const { etat, charge } = useChargement()

async function chargeBannieres () {
  const { data } = await api.get('/bannieres')
  bannieres.value = data.bannieres
  duJour.value = data.du_jour
}

onMounted(() => charge(chargeBannieres))

// après un changement : la bannière du jour a pu changer, ici comme dans le bandeau
async function rafraichit () {
  try {
    await chargeBannieres()
  } catch (err) {
    // la liste affichée reste celle d'avant
  }
  chargeBanniereDuJour()
}

// --- ajout

const televerseur = ref()
const progression = ref(null)

// appelé par le composant FileUpload dès qu'une image est choisie
async function televerse (event) {
  const fichier = event.files[0]
  if (!fichier) return
  progression.value = 0
  try {
    await envoieFichier('/bannieres', fichier, {
      onUploadProgress: (e) => { progression.value = e.total ? Math.round(e.loaded / e.total * 100) : null }
    })
    toast.add({ severity: 'success', summary: 'Bannière ajoutée', life: 3000 })
    await rafraichit()
  } catch (err) {
    const status = err.response?.status
    toast.add({
      severity: 'error',
      summary: status === 413
        ? 'Cette image est trop volumineuse.'
        : status === 400 ? "Ce fichier n'est pas une image (png, jpg, gif, webp ou svg)." : "L'image n'a pas pu être envoyée.",
      life: 6000
    })
  } finally {
    progression.value = null
    televerseur.value?.clear()
  }
}

// --- modification

async function modifie (banniere, champs) {
  Object.assign(banniere, champs)
  try {
    await api.put('/bannieres/' + banniere.id, champs)
  } catch (err) {
    toast.add({ severity: 'error', summary: "La modification n'a pas pu être enregistrée.", life: 6000 })
  }
  await rafraichit()
}

// cadrage, au curseur ou au clavier : affiché tout de suite, enregistré une
// fois la valeur stabilisée
const minuteries = {}

function cadre (banniere, valeur) {
  banniere.cadrage = valeur
  clearTimeout(minuteries[banniere.id])
  minuteries[banniere.id] = setTimeout(() => modifie(banniere, { cadrage: valeur }), 500)
}

function supprime (banniere) {
  confirmeSuppression(
    'Supprimer la bannière',
    'Supprimer définitivement cette bannière et son image ?',
    async () => {
      try {
        await api.delete('/bannieres/' + banniere.id)
        toast.add({ severity: 'success', summary: 'Bannière supprimée', life: 3000 })
        await rafraichit()
      } catch (err) {
        toast.add({ severity: 'error', summary: "La bannière n'a pas pu être supprimée.", life: 6000 })
      }
    }
  )
}

function apercu (banniere) {
  return { backgroundImage: `url("${banniere.url}")`, backgroundPosition: `center ${banniere.cadrage}%` }
}
</script>

<template>
  <div>
    <h2 class="titre-bannieres">L'occasion de montrer de belles photos aux collègues avec la bannière</h2>
    <ul class="discret consignes">
      <li>Les bannières sont visibles par tous les collègues, en tête de chaque page de l'intranet.</li>
      <li>
        L'image du bandeau change chaque jour, tirée au hasard parmi les bannières actives :
        chacune passe une fois avant qu'un nouveau tirage ne commence.
      </li>
      <li>Préférez des photos en paysage, larges d'au moins 1 920 pixels.</li>
      <li>Le curseur « Cadrage » choisit la partie de l'image gardée dans le bandeau.</li>
    </ul>

    <div class="ajout">
      <FileUpload
        ref="televerseur"
        mode="basic"
        name="fichier"
        accept="image/*"
        choose-label="Ajouter une bannière"
        choose-icon="pi pi-upload"
        custom-upload
        auto
        :disabled="progression !== null"
        @uploader="televerse"
      />
      <ProgressBar v-if="progression !== null" :value="progression" />
    </div>

    <EtatChargement :etat="etat" erreur="Les bannières n'ont pas pu être chargées. Réessayez dans un instant.">
      <Message v-if="!bannieres.length" severity="info" :closable="false">
        Aucune bannière : l'image par défaut est affichée.
      </Message>

      <ol class="liste">
        <li v-for="(banniere, index) in bannieres" :key="banniere.id" class="banniere" :class="{ inactive: !banniere.active }">
          <div class="corps">
            <div class="apercu" :style="apercu(banniere)" role="img" :aria-label="'Bannière ' + (index + 1)" />
            <div class="reglages">
              <Tag v-if="banniere.id === duJour" icon="pi pi-calendar" value="Aujourd'hui" />
              <span class="reglage">
                <ToggleSwitch
                  :model-value="banniere.active" :input-id="'active-' + banniere.id"
                  @update:model-value="modifie(banniere, { active: $event })"
                />
                <label :for="'active-' + banniere.id">Active</label>
              </span>
              <span class="reglage cadrage">
                <label :id="'libelle-cadrage-' + banniere.id">Cadrage</label>
                <span class="discret">haut</span>
                <Slider
                  :model-value="banniere.cadrage" :aria-labelledby="'libelle-cadrage-' + banniere.id"
                  @update:model-value="cadre(banniere, $event)"
                />
                <span class="discret">bas</span>
              </span>
              <span class="discret">Ajoutée par {{ banniere.auteur || 'inconnu' }}</span>
            </div>
          </div>
          <div class="actions">
            <Button
              as="a" v-tooltip.left="'Voir l\'image entière'" :href="banniere.url" target="_blank"
              icon="pi pi-external-link" text rounded severity="secondary" aria-label="Voir l'image entière"
            />
            <Button v-tooltip.left="'Supprimer'" icon="pi pi-trash" text rounded severity="danger" aria-label="Supprimer" @click="supprime(banniere)" />
          </div>
        </li>
      </ol>
    </EtatChargement>
  </div>
</template>

<style scoped>
.titre-bannieres {
  margin: 0.5rem 0;
  font-size: 1.3rem;
}

.consignes {
  margin: 0 0 1rem;
  padding-left: 1.4rem;
}

.consignes li + li {
  margin-top: 0.2rem;
}

.ajout {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: center;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--p-content-border-color);
}

.ajout .p-progressbar {
  flex: 1;
  min-width: 10rem;
}

.liste {
  margin: 0;
  padding: 0;
  list-style: none;
}

.banniere {
  display: flex;
  gap: 1rem;
  align-items: center;
  padding: 1rem 0;
  border-bottom: 1px solid var(--p-content-border-color);
}

.banniere.inactive .apercu {
  opacity: 0.4;
}



.corps {
  flex: 1;
  min-width: 0;
}

/* même proportion que le grand bandeau de l'accueil */
.apercu {
  aspect-ratio: 1280 / 230;
  border-bottom: 3px solid var(--orange-pnc);
  border-radius: 4px;
  background-size: cover;
}

.reglages {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem 1.5rem;
  align-items: center;
  margin-top: 0.6rem;
}

.reglage {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}

.cadrage .p-slider {
  width: 10rem;
}

.reglages .discret {
  margin: 0;
}

.actions {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}

@media (max-width: 600px) {
  .banniere {
    flex-wrap: wrap;
  }
  .actions {
    flex-direction: row;
  }
}
</style>
