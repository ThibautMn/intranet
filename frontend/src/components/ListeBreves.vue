<script setup>
import { computed, ref, watch } from 'vue'
import { useConfirm } from 'primevue/useconfirm'
import { useToast } from 'primevue/usetoast'

import api from '@/core/api'
import { formatJour } from '@/core/dates'
import { useAuthStore } from '@/store/auth'
import ContenuMd from '@/components/ContenuMd.vue'

const auth = useAuthStore()
const confirm = useConfirm()
const toast = useToast()

const props = defineProps({
  depot: { type: String, required: true }
})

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
    const { data } = await api.get('/breves/' + encodeURIComponent(props.depot), {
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
  confirm.require({
    header: 'Supprimer la brève',
    message: `Supprimer définitivement la brève « ${breve.titre} » ?`,
    icon: 'pi pi-exclamation-triangle',
    acceptProps: { label: 'Supprimer', severity: 'danger' },
    rejectProps: { label: 'Annuler', severity: 'secondary', text: true },
    accept: async () => {
      try {
        await api.delete(`/breves/${encodeURIComponent(props.depot)}/${breve.id}`)
        breves.value = breves.value.filter((b) => b.id !== breve.id)
        total.value -= 1
        toast.add({ severity: 'success', summary: 'Brève supprimée', life: 3000 })
      } catch (err) {
        toast.add({ severity: 'error', summary: "La brève n'a pas pu être supprimée.", life: 6000 })
      }
    }
  })
}

watch(() => props.depot, () => {
  breves.value = []
  total.value = 0
  chargeSuite()
}, { immediate: true })
</script>

<template>
  <div class="breves-container">
    <p v-if="auth.estConnecte" class="ajout print-hidden">
      <slot name="ajout" />
      <Button as="router-link" icon="pi pi-plus" label="Ajouter une brève" size="small" :to="{ name: 'edition-breve', params: { depot } }" />
    </p>
    <Message v-if="erreur" severity="error" :closable="false">Les brèves n'ont pas pu être chargées.</Message>
    <Message v-else-if="!charge && !breves.length" severity="info" :closable="false">
      Aucune brève n'a encore été postée sur le fil « {{ depot }} ».
    </Message>
    <div v-if="charge && !breves.length" class="chargement">
      <ProgressSpinner aria-label="Chargement" />
    </div>

    <article v-for="breve in breves" :key="breve.id" class="breve carte">
      <header>
        <div class="titre">
          <h1 class="breve-title">{{ breve.titre }}</h1>
          <div v-if="auth.estConnecte" class="outils-breve print-hidden">
            <Button
              as="router-link"
              v-tooltip.top="'Modifier'"
              text rounded severity="secondary"
              icon="pi pi-pencil"
              aria-label="Modifier"
              :to="{ name: 'edition-breve', params: { depot, id: breve.id } }"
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
        </div>
        <p class="breve-subtitle discret">
          <template v-if="breve.auteur">Par {{ breve.auteur }}, le </template>
          <template v-else>Le </template>{{ formatJour(breve.date_publication) }}
        </p>
      </header>
      <ContenuMd class="breve-text" :html="breve.html" />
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
.ajout {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  justify-content: flex-end;
  margin: 0 0 1rem;
}

.breve {
  margin: 0 0 1.5rem;
  border-top: 3px solid var(--orange-pnc);
}

.titre {
  display: flex;
  gap: 1rem;
  align-items: flex-start;
  justify-content: space-between;
}

.breve-title {
  margin: 0;
  font-size: 1.6rem;
}

.outils-breve {
  display: flex;
  flex-shrink: 0;
  margin-top: -0.4rem;
}

.breve-subtitle {
  margin: 0.3rem 0 1rem;
  padding-bottom: 0.8rem;
  border-bottom: 1px solid var(--p-content-border-color);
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
