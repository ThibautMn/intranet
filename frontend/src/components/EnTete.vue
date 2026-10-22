<script setup>
import { computed, watch } from 'vue'

import { useAuthStore } from '@/store/auth'
import { banniereDuJour, chargeBanniereDuJour } from '@/modules/bannieres/bannieres'

defineProps({
  // bandeau moins haut, pour les pages autres que l'accueil
  reduit: { type: Boolean, default: false }
})

const auth = useAuthStore()

// l'image change chaque jour (bannières gérées dans l'onglet « Bannières » de
// l'éditeur de menu) ; l'image par défaut sert quand il n'y en a pas, ou hors
// connexion. Au chargement, la dernière bannière lue s'affiche tout de suite
// (bannieres.js) ; tant que rien n'est connu, le bandeau reste sans image.
watch(() => [auth.pret, auth.user?.login], ([pret, login]) => {
  if (login) chargeBanniereDuJour()
  else if (pret && banniereDuJour.value === undefined) banniereDuJour.value = null
}, { immediate: true })

const style = computed(() => {
  const banniere = banniereDuJour.value
  if (banniere) return { '--image-bandeau': `url("${banniere.url}")`, '--cadrage-bandeau': banniere.cadrage + '%' }
  if (banniere === undefined) return { '--image-bandeau': 'none' }
  return {}
})
</script>

<template>
  <header class="main-header print-hidden" :class="{ reduit }" :style="style">
    <div class="interieur">
      <img src="@/assets/img/Spirale_orange_mini.png" alt="Logo du Parc national des Cévennes">
      <div class="page-title">
        <p class="organisme">Parc national des Cévennes</p>
        <p class="application">Intranet</p>
      </div>
    </div>
  </header>
</template>

<style scoped>
.main-header {
  height: 230px;
  margin-top: var(--hauteur-menu);
  border-bottom: 4px solid var(--orange-pnc);
  background-image: linear-gradient(to left, rgba(15, 23, 42, 0.55), rgba(15, 23, 42, 0) 60%), var(--image-bandeau, url("@/assets/img/PNC_agents.jpg"));
  background-position: center var(--cadrage-bandeau, 50%);
  background-color: #3f4b44;
  background-size: cover;
  transition: height 0.25s ease;
}

.interieur {
  display: flex;
  flex-direction: row-reverse;
  gap: 1.5rem;
  align-items: center;
  max-width: var(--largeur-max);
  height: 100%;
  margin: 0 auto;
  padding: 0 1.5rem;
}

.main-header img {
  height: 75%;
}

.page-title {
  color: white;
  font-weight: 700;
  line-height: 1.1;
  text-align: right;
  text-shadow: 0 2px 8px rgba(0, 0, 0, 0.7);
}

.page-title p {
  margin: 0;
}

.organisme {
  font-size: 2rem;
  font-weight: 500;
}

.application {
  font-size: 4.2rem;
  letter-spacing: -0.02em;
}

.reduit {
  height: 96px;
}

.reduit .organisme {
  font-size: 1.1rem;
}

.reduit .application {
  font-size: 2.1rem;
}

@media (max-width: 900px) {
  .main-header {
    height: 130px;
  }
  .reduit {
    height: 72px;
  }
  .organisme {
    font-size: 1.1rem;
  }
  .application {
    font-size: 2.2rem;
  }
  .reduit .organisme {
    font-size: 0.9rem;
  }
  .reduit .application {
    font-size: 1.5rem;
  }
}
</style>
