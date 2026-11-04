import { defineStore } from 'pinia'

import api from '@/core/api'

// Seule bande d'applications de l'accueil, à droite : les raccourcis propres à
// chaque utilisateur connecté (menu personnel, enregistré par /menu/personnel),
// modifiables par lui seul ; les applications communes y sont ajoutées par les
// applications par défaut (/menu/defauts).
export const BANDE_PERSONNELLE = { label: 'Applications personnelles', icone: 'ti ti-user' }

// lien de menu vide, avec tous ses champs ; options remplace les valeurs par défaut
export function nouveauLien (options = {}) {
  return { type: 'link', label: '', target: '', open_ext: false, icone: null, description: '', notice: '', ...options }
}

// Menu de navigation principal (elements) : liste d'éléments
// {type: 'link', label, target, open_ext, icone?, description?, notice?, desactive?} ou {type: 'group', label, columns: [[éléments]]} ;
// liens personnels de l'utilisateur connecté (personnel)
export const useMenuStore = defineStore('menu', {
  state: () => ({
    elements: [],
    personnel: []
  }),
  getters: {
    bandes: (state) => [{ ...BANDE_PERSONNELLE, liens: state.personnel }]
  },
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
    },
    // relit les liens personnels de l'utilisateur connecté ; l'erreur est propagée
    async relitPersonnel () {
      this.personnel = (await api.get('/menu/personnel')).data
    },
    // liens personnels de l'utilisateur connecté ; aucun sans connexion
    async chargePersonnel (connecte) {
      try {
        if (connecte) await this.relitPersonnel()
        else this.personnel = []
      } catch (err) {
        this.personnel = []
      }
    },
    async enregistrePersonnel (liens) {
      this.personnel = (await api.put('/menu/personnel', liens)).data
    }
  }
})
