<script setup>
import Tab from 'primevue/tab'
import TabList from 'primevue/tablist'
import TabPanel from 'primevue/tabpanel'
import TabPanels from 'primevue/tabpanels'
import Tabs from 'primevue/tabs'

// Onglets dessinés comme des intercalaires, un panneau par onglet.
// `onglets` : [{ valeur, libelle, icone?, nombre? }] (autres champs libres) ;
// le slot par défaut reçoit `onglet`, l'élément affiché.
// v-model (facultatif) : valeur de l'onglet ouvert, le premier par défaut.
const props = defineProps({
  onglets: { type: Array, required: true }
})
const ouvert = defineModel({ type: String })
if (ouvert.value === undefined) ouvert.value = props.onglets[0]?.valeur
</script>

<template>
  <Tabs v-model:value="ouvert" class="onglets">
    <TabList>
      <Tab v-for="onglet in onglets" :key="onglet.valeur" :value="onglet.valeur">
        <i v-if="onglet.icone" :class="onglet.icone" aria-hidden="true" /> {{ onglet.libelle }}
        <Tag v-if="onglet.nombre !== undefined" severity="secondary" :value="onglet.nombre" rounded />
      </Tab>
    </TabList>
    <TabPanels>
      <TabPanel v-for="onglet in onglets" :key="onglet.valeur" :value="onglet.valeur">
        <slot :onglet="onglet" />
      </TabPanel>
    </TabPanels>
  </Tabs>
</template>

<style scoped>
/* celui qui est ouvert est blanc, surligné en orange et se raccorde au panneau ;
   les autres sont grisés */
.onglets :deep(.p-tablist-tab-list) {
  gap: 0.4rem;
  border-bottom: 2px solid var(--orange-pnc);
}

.onglets :deep(.p-tablist-active-bar) {
  display: none;
}

.onglets :deep(.p-tab) {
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

.onglets :deep(.p-tab:not(.p-tab-active):hover) {
  background: var(--p-surface-200);
  color: var(--p-text-color);
}

.onglets :deep(.p-tab.p-tab-active) {
  border-color: var(--orange-pnc);
  border-top-width: 4px;
  border-bottom-color: var(--p-content-background);
  background: var(--p-content-background);
  color: var(--p-text-color);
}

/* le panneau n'a pas de marge propre : la carte autour en a déjà */
.onglets :deep(.p-tabpanels) {
  padding: 1rem 0 0;
}
</style>
