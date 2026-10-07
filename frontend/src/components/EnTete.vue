<script setup>
defineProps({
  // bandeau moins haut, pour les pages autres que l'accueil
  reduit: { type: Boolean, default: false }
})
</script>

<template>
  <header class="main-header print-hidden" :class="{ reduit }">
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
  background-image: linear-gradient(to left, rgba(15, 23, 42, 0.55), rgba(15, 23, 42, 0) 60%), url("@/assets/img/PNC_agents.jpg");
  background-position: center;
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
