<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import api from '@/core/api'
import { useAuthStore } from '@/store/auth'
import { annuaireActif, idsCriteres, parametres } from './annuaire'
import ChampAnnuaire from './ChampAnnuaire.vue'

// Encart de la colonne d'outils : recherche dans l'annuaire. Sur la page Annuaire,
// il liste les critères de la recherche affichée (pris dans l'adresse) et son champ
// en ajoute un. Absent si l'annuaire n'est pas configuré ; réservé aux utilisateurs
// connectés, comme dans tizoutis.
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const actif = ref(false)
const criteres = ref([])

const ids = computed(() => route.name === 'annuaire' ? idsCriteres(route.query.s) : [])

onMounted(async () => {
  actif.value = await annuaireActif()
})

watch(ids, async (liste) => {
  if (!liste.length) {
    criteres.value = []
    return
  }
  try {
    const { data } = await api.get('/annuaire/lib_entites', { params: parametres(liste) })
    // dans l'ordre où on les a choisis
    criteres.value = liste.map((id) => data.find((e) => e.id === id)).filter(Boolean)
  } catch (err) {
    criteres.value = []
  }
}, { immediate: true })

function recherche (nouveaux) {
  router.push({ name: 'annuaire', query: nouveaux.length ? { s: nouveaux } : {} })
}

function ajoute (entite) {
  if (!ids.value.includes(entite.id)) recherche([...ids.value, entite.id])
}

function retire (id) {
  recherche(ids.value.filter((x) => x !== id))
}
</script>

<template>
  <aside v-if="actif" class="encart-annuaire carte print-hidden">
    <h1>
      <router-link :to="{ name: 'annuaire' }"><i class="pi pi-address-book" aria-hidden="true" /> Annuaire</router-link>
    </h1>
    <template v-if="auth.estConnecte">
      <ul v-if="criteres.length" class="criteres">
        <li v-for="c in criteres" :key="c.id">
          <span class="critere"><strong>{{ c.label }}</strong> <small v-if="c.fonction">{{ c.fonction }}</small></span>
          <Button v-tooltip.top="'Retirer ce critère'" icon="pi pi-times" text rounded size="small" severity="secondary" aria-label="Retirer ce critère" @click="retire(c.id)" />
        </li>
      </ul>
      <ChampAnnuaire :placeholder="criteres.length ? 'Ajouter un critère…' : 'Chercher un contact, un groupe…'" @choisi="ajoute" />
      <p v-if="criteres.length" class="discret aide">Plusieurs critères : éléments communs à tous.</p>
    </template>
    <p v-else class="discret">
      <router-link :to="{ name: 'login', query: { retour: route.fullPath } }">Connectez-vous</router-link>
      pour consulter l'annuaire.
    </p>
  </aside>
</template>

<style scoped>
.encart-annuaire {
  padding: 1.2rem 1.3rem;
}

h1 {
  margin: 0 0 0.6rem;
  font-size: 1.05rem;
}

h1 a {
  color: inherit;
  text-decoration: none;
}

h1 a:hover {
  color: var(--p-primary-700);
}

h1 i {
  margin-right: 0.3rem;
  color: var(--orange-pnc);
}

p {
  margin: 0;
}

.criteres {
  margin: 0 0 0.5rem;
  padding: 0;
  list-style: none;
}

.criteres li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.3rem;
  padding: 0.15rem 0.15rem 0.15rem 0.7rem;
  border-radius: 8px;
  background-color: var(--p-primary-50);
}

.critere {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.25;
}

.critere small {
  color: var(--p-text-muted-color);
}

.aide {
  margin-top: 0.4rem;
}
</style>
