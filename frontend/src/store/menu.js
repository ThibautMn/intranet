import { defineStore } from 'pinia'

import api from '@/core/api'

// Bandes d'applications communes à gauche de l'accueil, avec l'icône et la
// description de chaque lien. Leurs liens sont enregistrés à part, dans le menu
// « accueil » (indépendant du menu principal), modifiables par les administrateurs
// dans l'éditeur de menu.
export const GROUPES_ACCUEIL = [
  { label: 'Applications internes', icone: 'ti ti-device-laptop' }
]

// Bande des raccourcis propres à chaque utilisateur connecté, sous les bandes communes
// (menu personnel, enregistré par /menu/personnel), modifiable par lui seul.
export const BANDE_PERSONNELLE = { label: 'Applications personnelles', icone: 'ti ti-user' }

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

// Bandes de l'accueil [{label, icone, liens}], lues dans le menu « accueil »
// (liste de groupes {type: 'group', label, columns: [liens]}). Tant que celui-ci n'a
// jamais été enregistré (liste vide), elles reprennent les liens des groupes de même
// libellé du menu principal.
export function bandesAccueil (accueil, principal) {
  const source = accueil.length ? accueil : principal
  return GROUPES_ACCUEIL.map((g) => {
    const groupe = groupeMenu(source, g.label)
    const liens = groupe ? groupe.columns.flat().filter((l) => l.type === 'link') : []
    return { ...g, liens }
  })
}

// contenu du menu « accueil » à enregistrer, à partir des bandes
export function contenuAccueil (bandes) {
  return bandes.map((b) => ({ type: 'group', label: b.label, columns: [b.liens] }))
}

// lien de menu vide, avec tous ses champs ; options remplace les valeurs par défaut
export function nouveauLien (options = {}) {
  return { type: 'link', label: '', target: '', open_ext: false, icone: null, description: '', notice: '', ...options }
}

// Menu de navigation principal (elements) : liste d'éléments
// {type: 'link', label, target, open_ext, icone?, description?, notice?, desactive?} ou {type: 'group', label, columns: [[éléments]]} ;
// menu des bandes communes de l'accueil (accueil, voir bandesAccueil) ; liens
// personnels de l'utilisateur connecté (personnel)
export const useMenuStore = defineStore('menu', {
  state: () => ({
    elements: [],
    accueil: [],
    personnel: []
  }),
  getters: {
    bandes: (state) => [...bandesAccueil(state.accueil, state.elements), { ...BANDE_PERSONNELLE, liens: state.personnel }]
  },
  actions: {
    async charge () {
      const [principal, accueil] = await Promise.allSettled([api.get('/menu/principal'), api.get('/menu/accueil')])
      this.elements = principal.status === 'fulfilled' ? principal.value.data : [{ type: 'link', label: 'Accueil', target: '/' }]
      this.accueil = accueil.status === 'fulfilled' ? accueil.value.data : []
    },
    async enregistre (elements) {
      this.elements = (await api.put('/menu/principal', elements)).data
    },
    async enregistreAccueil (bandes) {
      this.accueil = (await api.put('/menu/accueil', contenuAccueil(bandes))).data
    },
    // liens personnels de l'utilisateur connecté ; aucun sans connexion
    async chargePersonnel (connecte) {
      try {
        this.personnel = connecte ? (await api.get('/menu/personnel')).data : []
      } catch (err) {
        this.personnel = []
      }
    },
    async enregistrePersonnel (liens) {
      this.personnel = (await api.put('/menu/personnel', liens)).data
    }
  }
})
