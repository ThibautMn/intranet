<script setup>
import { ref, watch } from 'vue'

import api from '@/core/api'
import { useAuthStore } from '@/store/auth'
import ContenuMd from '@/components/ContenuMd.vue'

const auth = useAuthStore()

// capsule du jour de l'utilisateur connecté (null : aucune à montrer)
const capsule = ref(null)

// le serveur choisit la capsule et note qu'elle a été vue
watch(() => auth.estConnecte, async (connecte) => {
  capsule.value = null
  if (!connecte) return
  try {
    capsule.value = (await api.get('/capsules/du-jour')).data.capsule
  } catch (err) {
    capsule.value = null
  }
}, { immediate: true })
</script>

<template>
  <aside v-if="capsule" class="capsule carte print-hidden">
    <div class="capsule-entete">
      <h1><i class="pi pi-lightbulb" aria-hidden="true" /> {{ capsule.titre || 'Le saviez-vous ?' }}</h1>
      <Tag v-if="capsule.niveau === 'nouvel_arrivant'" value="Bienvenue !" rounded />
    </div>
    <ContenuMd class="capsule-texte" :html="capsule.html" />
  </aside>
</template>

<style scoped>
.capsule {
  margin: 0 0 1.5rem;
  padding: 1.2rem 1.5rem;
  border-left: 5px solid var(--orange-pnc);
  background-color: var(--p-primary-50);
}

.capsule-entete {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 0.6rem;
}

.capsule-entete .p-tag {
  flex-shrink: 0;
}

h1 {
  margin: 0;
  font-size: 1.3rem;
}

h1 .pi {
  font-size: 1.2rem;
}

.capsule-texte {
  font-size: 1.1rem;
}

.capsule-texte :deep(p:last-child) {
  margin-bottom: 0;
}
</style>
