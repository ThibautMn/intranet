import { defineStore } from 'pinia'

import api from '@/core/api'

// Groupes du menu dont les liens sont aussi présentés en bandes à gauche de l'accueil,
// avec l'icône et la description de chaque lien (modifiables dans l'éditeur de menu)
export const GROUPES_ACCUEIL = [
  { label: 'Applications internes', icone: 'ti ti-device-laptop' },
  { label: 'Applications SIG', icone: 'ti ti-stack-2' }
]

function normalise (texte) {
  return texte.normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim().toLowerCase()
}

// premier groupe portant ce libellé (sans tenir compte de la casse ni des accents),
// à n'importe quelle profondeur ; null s'il n'y en a pas
export function groupeMenu (elements, label) {
  for (const element of elements) {
    if (element.type !== 'group') continue
    if (normalise(element.label) === normalise(label)) return element
    for (const colonne of element.columns) {
      const trouve = groupeMenu(colonne, label)
      if (trouve) return trouve
    }
  }
  return null
}

// lien de menu vide, avec tous ses champs ; options remplace les valeurs par défaut
export function nouveauLien (options = {}) {
  return { type: 'link', label: '', target: '', open_ext: false, icone: null, description: '', notice: '', ...options }
}

// Menu de navigation principal : liste d'éléments
// {type: 'link', label, target, open_ext, icone?, description?, notice?} ou {type: 'group', label, columns: [[éléments]]}
export const useMenuStore = defineStore('menu', {
  state: () => ({
    elements: []
  }),
  actions: {
    async charge () {
      try {
        this.elements = (await api.get('/menu/principal')).data
      } catch (err) {
        this.elements = [{ type: 'link', label: 'Accueil', target: '/' }]
      }
    },
    async enregistre (elements) {
      this.elements = (await api.put('/menu/principal', elements)).data
    }
  }
})
