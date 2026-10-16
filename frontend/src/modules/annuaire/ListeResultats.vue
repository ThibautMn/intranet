<script setup>
import { computed, reactive } from 'vue'
import { useToast } from 'primevue/usetoast'

import { parametres, telecharge } from './annuaire'
import FicheEntite from './FicheEntite.vue'

// Liste d'entités de l'annuaire, regroupées par type. Les sections de contacts
// ont leurs outils : écrire à tous, copier les adresses, exports CSV et VCard.
const props = defineProps({
  titre: { type: String, required: true },
  entites: { type: Array, required: true },
  // critères de la recherche, pour les exports
  criteres: { type: Array, default: () => [] },
  // exports et outils de messagerie
  outils: { type: Boolean, default: false }
})

const toast = useToast()

const SECTIONS = [
  { type: 'correspondant', titre: 'Correspondants', icone: 'pi pi-user' },
  { type: 'entreprise', titre: 'Entreprises', icone: 'pi pi-briefcase' },
  { type: 'commune', titre: 'Communes', icone: 'pi pi-building' },
  { type: 'entite', titre: 'Groupes', icone: 'pi pi-users' }
]

const replie = reactive({})

const sections = computed(() => SECTIONS
  .map((s) => ({ ...s, entites: props.entites.filter((e) => e.type_entite === s.type) }))
  .filter((s) => s.entites.length))

function adresses (section) {
  return section.entites.filter((e) => e.email).map((e) => `${e.label} <${e.email}>`).join(', ')
}

async function copie (section) {
  try {
    await navigator.clipboard.writeText(adresses(section))
    toast.add({ severity: 'success', summary: 'Adresses copiées', life: 2500 })
  } catch (err) {
    toast.add({ severity: 'error', summary: 'La copie a échoué', life: 4000 })
  }
}

async function exporte (section, format) {
  try {
    await telecharge('/annuaire/entites', parametres(props.criteres, { type: section.type, format }),
      `annuaire.${format === 'vcard' ? 'vcf' : 'csv'}`)
  } catch (err) {
    toast.add({ severity: 'error', summary: "L'export a échoué", life: 4000 })
  }
}
</script>

<template>
  <section class="resultats">
    <h2>{{ titre }}</h2>
    <p v-if="!sections.length" class="discret">Aucun élément.</p>
    <div v-for="s in sections" :key="s.type" class="section">
      <div class="entete">
        <button type="button" class="titre" :aria-expanded="!replie[s.type]" @click="replie[s.type] = !replie[s.type]">
          <i :class="s.icone" aria-hidden="true" /> {{ s.titre }} <span class="nombre">{{ s.entites.length }}</span>
          <i class="pi" :class="replie[s.type] ? 'pi-chevron-down' : 'pi-chevron-up'" aria-hidden="true" />
        </button>
        <span v-if="outils && s.type !== 'entite'" class="outils">
          <Button
            v-if="adresses(s)"
            v-tooltip.top="'Écrire à tous'"
            as="a"
            :href="'mailto:' + adresses(s)"
            icon="pi pi-envelope"
            text
            size="small"
            aria-label="Écrire à tous"
          />
          <Button v-if="adresses(s)" v-tooltip.top="'Copier les adresses'" icon="pi pi-copy" text size="small" aria-label="Copier les adresses" @click="copie(s)" />
          <Button v-tooltip.top="'Exporter au format CSV'" icon="pi pi-download" text size="small" aria-label="Exporter au format CSV" @click="exporte(s, 'csv')" />
          <Button v-tooltip.top="'Exporter au format VCard'" icon="pi pi-id-card" text size="small" aria-label="Exporter au format VCard" @click="exporte(s, 'vcard')" />
        </span>
      </div>
      <div v-show="!replie[s.type]">
        <FicheEntite v-for="e in s.entites" :key="e.id" :entite="e" />
      </div>
    </div>
  </section>
</template>

<style scoped>
h2 {
  margin-top: 0;
}

.section + .section {
  margin-top: 1.2rem;
}

.entete {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
}

.titre {
  padding: 0;
  border: 0;
  background: none;
  color: var(--p-text-color);
  font: inherit;
  font-size: 1.1rem;
  font-weight: 600;
  cursor: pointer;
}

.titre > i:first-child {
  color: var(--orange-pnc);
}

.nombre {
  margin: 0 0.3rem;
  padding: 0 0.45rem;
  border-radius: 1rem;
  background-color: var(--p-primary-50);
  color: var(--p-primary-700);
  font-size: 0.85rem;
}
</style>
