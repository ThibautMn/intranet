<script setup>
import { computed, onMounted, ref } from 'vue'
import { useToast } from 'primevue/usetoast'

import api from '@/core/api'
import { GROUPES_ACCUEIL, groupeMenu, useMenuStore } from '@/store/menu'
import BandeApplications from '@/components/BandeApplications.vue'
import MenuApplications from './MenuApplications.vue'
import MenuColonne from './MenuColonne.vue'

const menuStore = useMenuStore()
const toast = useToast()

// copie de travail : le menu affiché ne change qu'à l'enregistrement
const elements = ref([])
// 'charge' | 'ok' | 'erreur'
const etat = ref('charge')
const message = ref('')
const enCours = ref(false)
// état enregistré, pour signaler les modifications en attente
const reference = ref('[]')
const modifie = computed(() => JSON.stringify(elements.value) !== reference.value)
// heure du dernier enregistrement réussi
const enregistreA = ref(null)

function prend (contenu) {
  elements.value = contenu
  reference.value = JSON.stringify(contenu)
}

onMounted(async () => {
  try {
    prend((await api.get('/menu/principal')).data)
    etat.value = 'ok'
  } catch (err) {
    etat.value = 'erreur'
  }
})

// groupes présentés en bandes sur l'accueil, avec leur groupe dans la copie de travail
const encarts = computed(() => GROUPES_ACCUEIL.map((g) => ({ ...g, groupe: groupeMenu(elements.value, g.label) })))

function creeGroupe (label) {
  elements.value.push({ type: 'group', label, columns: [[]] })
}

async function enregistre () {
  enCours.value = true
  message.value = ''
  try {
    await menuStore.enregistre(elements.value)
    // on reprend ce que le serveur a réellement enregistré
    prend(JSON.parse(JSON.stringify(menuStore.elements)))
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
  <Message v-if="etat === 'erreur'" severity="error" :closable="false">Le menu n'a pas pu être chargé.</Message>

  <form v-else-if="etat === 'ok'" class="edition carte" @submit.prevent="enregistre">
    <h1>Modifier le menu</h1>

    <section v-for="encart in encarts" :key="encart.label" class="encart">
      <h2><i :class="encart.icone" aria-hidden="true" /> {{ encart.label }}</h2>
      <p class="discret">
        Liens affichés à gauche de l'accueil, avec leur icône et une courte description.
        Ce sont les liens du groupe « {{ encart.label }} » du menu principal (Boite à outils) :
        une application ajoutée, modifiée ou supprimée ici l'est aussi dans le menu, après enregistrement.
      </p>
      <div v-if="encart.groupe" class="encart-contenu">
        <div class="encart-edition">
          <MenuApplications v-model="encart.groupe.columns" />
        </div>
        <div class="encart-apercu">
          <h3>Aperçu</h3>
          <BandeApplications :elements="elements" :groupe="encart.label" :icone="encart.icone" apercu />
        </div>
      </div>
      <template v-else>
        <Message severity="warn" :closable="false">Le menu n'a pas de groupe « {{ encart.label }} ».</Message>
        <Button label="Créer le groupe" icon="pi pi-plus" severity="secondary" outlined size="small" @click="creeGroupe(encart.label)" />
      </template>
    </section>

    <h2 class="menu-complet">Menu complet</h2>
    <p>
      Un groupe de premier niveau ouvre un panneau ; ses colonnes contiennent des groupes (les titres orange),
      dont les colonnes contiennent les liens.
    </p>
    <MenuColonne v-model="elements" />

    <Message v-if="message" severity="error" :closable="false">{{ message }}</Message>

    <div class="actions barre">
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

.statut.enregistre {
  background-color: var(--p-green-50);
  color: var(--p-green-700);
}

.encart {
  margin: 1.5rem 0;
  padding: 1rem 1.2rem 1.2rem;
  border: 1px solid var(--p-content-border-color);
  border-left: 4px solid var(--orange-pnc);
  border-radius: 8px;
  background-color: var(--p-surface-50);
}

.menu-complet {
  margin-top: 2rem;
}

.encart h2 {
  margin-top: 0;
}

.encart h2 i {
  margin-right: 0.3rem;
  color: var(--orange-pnc);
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
