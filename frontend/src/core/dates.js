const JOUR = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long' })
const JOUR_HEURE = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'short', timeStyle: 'short' })

// "20 mars 2026"
export function formatJour (iso) {
  return iso ? JOUR.format(new Date(iso)) : ''
}

// "16/09/2026 18:09"
export function formatJourHeure (iso) {
  return iso ? JOUR_HEURE.format(new Date(iso)) : ''
}
