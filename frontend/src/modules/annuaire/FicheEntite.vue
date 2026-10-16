<script setup>
import { computed, ref } from 'vue'
import { useToast } from 'primevue/usetoast'

import { telecharge } from './annuaire'

// Fiche d'une entité de l'annuaire (correspondant, entreprise, commune ou groupe),
// en lecture seule : elle se modifie dans tizoutis.
const props = defineProps({
  entite: { type: Object, required: true }
})

const toast = useToast()
const deplie = ref(false)

const e = computed(() => props.entite)
const adresse = computed(() => [e.value.organisme, e.value.adresse, e.value.adresse2, e.value.code_postal].filter(Boolean))
const gerant = computed(() => [e.value.prenom_gerant, e.value.nom_gerant].filter(Boolean).join(' '))
const aComplement = computed(() => adresse.value.length || gerant.value || e.value.telephone2 || e.value.alt_email ||
  e.value.observations || e.value.parents?.length || e.value.relations?.length)

async function exporteVcard () {
  try {
    await telecharge(`/annuaire/entite/${e.value.id}`, { format: 'vcard' }, `${e.value.label}.vcf`)
  } catch (err) {
    toast.add({ severity: 'error', summary: "L'export VCard a échoué", life: 4000 })
  }
}
</script>

<template>
  <article class="fiche">
    <header>
      <h3><small v-if="e.civilite">{{ e.civilite }}</small> {{ e.label }}</h3>
      <Button
        v-if="e.type_entite === 'correspondant'"
        v-tooltip.top="'Exporter au format VCard'"
        icon="pi pi-id-card"
        text
        size="small"
        aria-label="Exporter au format VCard"
        @click="exporteVcard"
      />
    </header>
    <div v-if="e.fonction" class="fonction">{{ e.fonction }}</div>
    <div class="coordonnees">
      <span v-if="e.telephone"><i class="pi pi-phone" aria-hidden="true" /> <a :href="'tel:' + e.telephone.replaceAll(' ', '')">{{ e.telephone }}</a></span>
      <span v-if="e.mobile"><i class="pi pi-mobile" aria-hidden="true" /> <a :href="'tel:' + e.mobile.replaceAll(' ', '')">{{ e.mobile }}</a></span>
      <span v-if="e.email"><i class="pi pi-envelope" aria-hidden="true" /> <a :href="'mailto:' + e.email">{{ e.email }}</a></span>
      <span v-if="e.site_internet"><i class="pi pi-globe" aria-hidden="true" />&nbsp;<a :href="e.site_internet" target="_blank" rel="noopener">{{ e.site_internet }}</a></span>
    </div>

    <template v-if="aComplement">
      <button type="button" class="deplie" :aria-expanded="deplie" @click="deplie = !deplie">
        <i class="pi" :class="deplie ? 'pi-chevron-up' : 'pi-chevron-down'" aria-hidden="true" />
        {{ deplie ? 'Moins' : 'Plus' }} d'informations
      </button>
      <div v-show="deplie" class="complement">
        <div v-if="gerant">
          <h4>Gérant</h4>
          {{ gerant }}
        </div>
        <div v-if="adresse.length">
          <h4>Adresse</h4>
          <div v-for="ligne in adresse" :key="ligne">{{ ligne }}</div>
        </div>
        <div v-if="e.telephone2 || e.alt_email" class="coordonnees">
          <span v-if="e.telephone2"><i class="pi pi-phone" aria-hidden="true" /> {{ e.telephone2 }}</span>
          <span v-if="e.alt_email"><i class="pi pi-envelope" aria-hidden="true" /> <a :href="'mailto:' + e.alt_email">{{ e.alt_email }}</a></span>
        </div>
        <div v-if="e.observations">
          <h4>Observations</h4>
          <div class="observations">{{ e.observations }}</div>
        </div>
        <div v-if="e.parents?.length">
          <h4>Groupes</h4>
          <span v-for="p in e.parents" :key="p.id" class="lien-entite">
            <router-link :to="{ name: 'annuaire', query: { s: p.id } }">{{ p.label }}</router-link>
          </span>
        </div>
        <div v-if="e.relations?.length">
          <h4>Relations</h4>
          <span v-for="r in e.relations" :key="r.id" class="lien-entite">
            <router-link :to="{ name: 'annuaire', query: { s: r.id } }">{{ r.label }}</router-link>
          </span>
        </div>
      </div>
    </template>
  </article>
</template>

<style scoped>
.fiche {
  margin-top: 0.6rem;
  padding: 0.6rem 0.8rem;
  border: 1px solid var(--p-content-border-color);
  border-radius: 8px;
}

header {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  justify-content: space-between;
}

h3 {
  margin: 0;
  font-size: 1.05rem;
}

h3 small {
  color: var(--p-text-muted-color);
  font-weight: normal;
}

h4 {
  margin: 0.6rem 0 0.2rem;
  font-size: 0.9rem;
}

.fonction {
  color: var(--p-text-muted-color);
}

.coordonnees {
  display: flex;
  flex-wrap: wrap;
  gap: 0.2rem 1.2rem;
  margin-top: 0.3rem;
  overflow-wrap: anywhere;
}

.coordonnees i {
  color: var(--orange-pnc);
}

.deplie {
  display: block;
  width: 100%;
  margin-top: 0.5rem;
  padding: 0.15rem;
  border: 0;
  border-top: 1px solid var(--p-content-border-color);
  background: none;
  color: var(--p-text-muted-color);
  font: inherit;
  font-size: 0.85rem;
  cursor: pointer;
}

.deplie:hover {
  color: var(--p-primary-700);
}

.observations {
  white-space: pre-line;
}

.lien-entite {
  display: inline-block;
  margin-right: 1rem;
}
</style>
