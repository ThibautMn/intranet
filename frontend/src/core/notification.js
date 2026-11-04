import { useToast } from 'primevue/usetoast'

// const { succes, erreur } = useNotification()
// succes('Capsule supprimée')  /  erreur("L'ordre n'a pas pu être enregistré.")
// `options` complète ou remplace le toast (life, detail, styleClass…).
export function useNotification () {
  const toast = useToast()
  return {
    succes: (summary, options = {}) => toast.add({ severity: 'success', summary, life: 3000, ...options }),
    erreur: (summary, options = {}) => toast.add({ severity: 'error', summary, life: 6000, ...options })
  }
}
