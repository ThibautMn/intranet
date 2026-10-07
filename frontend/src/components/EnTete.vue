<template>
  <header class="main-header print-hidden">
    <img src="@/assets/img/Spirale_orange_mini.png" alt="Logo du Parc national des Cévennes">
    <div class="page-title">
      <p class="organisme">Parc national des Cévennes</p>
      <p class="application">Intranet</p>
    </div>
  </header>
</template>

<style scoped>
.main-header {
  display: flex;
  flex-direction: row-reverse;
  align-items: flex-start;
  height: 250px;
  margin-top: var(--hauteur-menu);
  border-bottom: 6px solid var(--schiste);
  background-image: url("@/assets/img/PNC_agents.jpg");
  background-position: center;
  background-size: cover;
}

.main-header img {
  height: 220px;
  margin: 20px 20px 0 0;
}

.page-title {
  padding: 25px 30px 0 0;
  color: white;
  font-weight: bold;
  line-height: 1.1;
  text-align: right;
  text-shadow: 2px 2px 5px black;
}

.page-title p {
  margin: 0;
}

.organisme {
  font-size: 3.5em;
}

.application {
  font-size: 5.5em;
}

@media (max-width: 900px) {
  .main-header {
    height: 150px;
  }
  .main-header img {
    height: 110px;
  }
  .organisme {
    font-size: 1.6em;
  }
  .application {
    font-size: 2.6em;
  }
}
</style>
