<script setup>
import { computed, onMounted, ref } from 'vue'
import { useToast } from 'primevue/usetoast'

import api from '@/core/api'
import { useConfirmeSuppression } from '@/core/confirmation'
import { formatJour } from '@/core/dates'
import { useAuthStore } from '@/store/auth'
import BoutonDepliant from '@/components/BoutonDepliant.vue'
import ContenuMd from '@/components/ContenuMd.vue'

const auth = useAuthStore()
const confirmeSuppression = useConfirmeSuppression()
const toast = useToast()

const PAR_PAGE = 10

const breves = ref([])
const total = ref(0)
const charge = ref(false)
const erreur = ref(false)

const reste = computed(() => total.value - breves.value.length)

async function chargeSuite () {
  charge.value = true
  erreur.value = false
  try {
    const { data } = await api.get('/breves', {
      params: { limite: PAR_PAGE, debut: breves.value.length }
    })
    breves.value.push(...data.breves)
    total.value = data.total
  } catch (err) {
    erreur.value = true
  } finally {
    charge.value = false
  }
}

function supprime (breve) {
  confirmeSuppression(
    'Supprimer la brève',
    breve.titre
      ? `Supprimer définitivement la brève « ${breve.titre} » ?`
      : 'Supprimer définitivement cette brève ?',
    async () => {
      try {
        await api.delete('/breves/' + breve.id)
        breves.value = breves.value.filter((b) => b.id !== breve.id)
        total.value -= 1
        toast.add({ severity: 'success', summary: 'Brève supprimée', life: 3000 })
      } catch (err) {
        toast.add({ severity: 'error', summary: "La brève n'a pas pu être supprimée.", life: 6000 })
      }
    }
  )
}

onMounted(chargeSuite)
</script>

<template>
  <div class="breves-container">
    <Message v-if="erreur" severity="error" :closable="false">Les brèves n'ont pas pu être chargées.</Message>
    <Message v-else-if="!charge && !breves.length" severity="info" :closable="false">
      Aucune brève n'a encore été postée.
    </Message>
    <div v-if="charge && !breves.length" class="chargement">
      <ProgressSpinner aria-label="Chargement" />
    </div>

    <!-- bouton dans le coin haut droit de la première brève, qui reste sous
         le menu pendant le défilement -->
    <div v-if="auth.estConnecte" class="ajout print-hidden">
      <BoutonDepliant petit icone="pi pi-plus" libelle="Ajouter une brève" :to="{ name: 'edition-breve' }" />
    </div>
    <article v-for="breve in breves" :key="breve.id" class="breve carte" :class="{ 'avec-ajout': auth.estConnecte }">
      <h1 v-if="breve.titre" class="breve-title">{{ breve.titre }}</h1>
      <ContenuMd class="breve-text" :html="breve.html" />
      <footer>
        <p class="breve-auteur discret">
          <template v-if="breve.auteur">Par {{ breve.auteur }}, le </template>
          <template v-else>Le </template>{{ formatJour(breve.date_publication) }}
        </p>
        <div v-if="auth.estConnecte" class="outils-breve print-hidden">
          <Button
            v-if="breve.modifiable"
            as="router-link"
            v-tooltip.top="'Modifier'"
            text rounded severity="secondary"
            icon="pi pi-pencil"
            aria-label="Modifier"
            :to="{ name: 'edition-breve', params: { id: breve.id } }"
          />
          <Button
            v-if="auth.estAdmin"
            v-tooltip.top="'Supprimer'"
            icon="pi pi-trash"
            severity="danger"
            text
            rounded
            aria-label="Supprimer"
            @click="supprime(breve)"
          />
        </div>
      </footer>
    </article>

    <p v-if="reste > 0" class="suite print-hidden">
      <Button
        :label="`Voir les brèves plus anciennes (${reste})`"
        icon="pi pi-angle-down"
        outlined
        :loading="charge"
        @click="chargeSuite"
      />
    </p>
  </div>
</template>

<style scoped>
/* conteneur de hauteur nulle collé sous le menu : le bouton déborde sur la
   brève sans la décaler, à cheval sur ses bordures haute et droite */
.ajout {
  position: sticky;
  top: calc(var(--hauteur-menu) + 1.6rem);
  z-index: 2;
  height: 0;
}

.ajout .bouton-depliant {
  position: absolute;
  top: -1.375rem;
  right: -1.375rem;
}

/* place laissée à droite du texte pour le bouton, qui passe sur toutes les
   brèves pendant le défilement */
.avec-ajout {
  padding-right: 2.5rem;
}

.breve {
  margin: 0 0 1.5rem;
  border-top: 3px solid var(--orange-pnc);
}

.breve-title {
  margin: 0 0 1rem;
  font-size: 1.6rem;
}

/* auteur et date à gauche, boutons à droite, sous le texte */
.breve footer {
  display: flex;
  flex-wrap: wrap;
  gap: 0 1rem;
  align-items: center;
  justify-content: space-between;
  margin-top: 1rem;
  padding-top: 0.5rem;
  border-top: 1px solid var(--p-content-border-color);
}

.breve-auteur {
  margin: 0;
}

.outils-breve {
  display: flex;
  margin-left: auto;
}

.breve-text :deep(h1) {
  font-size: 1.3rem;
}

.breve-text :deep(h2) {
  font-size: 1.15rem;
}

.suite {
  text-align: center;
}
</style>
