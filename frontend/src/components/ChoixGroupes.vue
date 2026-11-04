<script setup>
import MultiSelect from 'primevue/multiselect'
import { pluriel } from '@/core/texte'

// Choix de groupes LDAP auxquels réserver un contenu (capsules, applications par défaut).
// `groupes` : les groupes proposés [{nom (en minuscules), libelle, membres}] ;
// v-model = les noms choisis, vide pour tout le monde.
defineProps({
  groupes: { type: Array, required: true },
  inputId: { type: String, default: undefined },
  placeholder: { type: String, default: 'Tout le monde' },
  size: { type: String, default: undefined }
})
const choisis = defineModel({ type: Array, default: () => [] })
</script>

<template>
  <MultiSelect
    v-model="choisis" :input-id="inputId" fluid :size="size"
    :options="groupes" option-label="libelle" option-value="nom"
    display="chip" filter filter-placeholder="Filtrer les groupes"
    :placeholder="placeholder" :max-selected-labels="10"
    empty-filter-message="Aucun groupe ne correspond" empty-message="Aucun groupe disponible"
  >
    <template #option="{ option }">
      <span>{{ option.libelle }}</span>
      <span v-if="option.membres !== null" class="discret membres">{{ pluriel(option.membres, 'membre') }}</span>
    </template>
  </MultiSelect>
</template>

<style scoped>
.membres {
  margin-left: auto;
  padding-left: 1rem;
}
</style>
