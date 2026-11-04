import { computed, ref } from 'vue'
import api from '@/core/api'

export const MESSAGE_LDAP = "L'annuaire LDAP n'a pas pu être lu : seuls les groupes déjà utilisés sont proposés."

// Groupes LDAP proposés à `adresse` (ceux de l'annuaire et ceux déjà utilisés).
// groupes : [{nom (en minuscules), libelle, membres}] ; ldap : faux si l'annuaire n'a pas pu être lu ;
// libelles : {nom: libelle} ; charge() ne lève jamais d'erreur
export function useGroupes (adresse) {
  const groupes = ref([])
  const ldap = ref(true)
  const libelles = computed(() => Object.fromEntries(groupes.value.map((groupe) => [groupe.nom, groupe.libelle])))

  async function charge () {
    try {
      const { data } = await api.get(adresse)
      groupes.value = data.groupes
      ldap.value = data.ldap
    } catch (err) {
      ldap.value = false
    }
  }

  return { groupes, ldap, libelles, charge }
}
