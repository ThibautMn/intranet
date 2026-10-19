import { useConfirm } from 'primevue/useconfirm'

// Demande de confirmation avant une suppression, dans le <ConfirmDialog>
// d'App.vue. À appeler dans le setup d'un composant (comme useConfirm) :
//   const confirmeSuppression = useConfirmeSuppression()
//   confirmeSuppression('Supprimer la page', 'Supprimer… ?', async () => { … })
export function useConfirmeSuppression () {
  const confirm = useConfirm()
  return (header, message, accept) => confirm.require({
    header,
    message,
    icon: 'pi pi-exclamation-triangle',
    acceptProps: { label: 'Supprimer', severity: 'danger' },
    rejectProps: { label: 'Annuler', severity: 'secondary', text: true },
    accept
  })
}
