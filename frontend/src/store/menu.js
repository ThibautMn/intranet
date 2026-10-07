import { defineStore } from 'pinia'

import api from '@/core/api'

// Menu de navigation principal : liste d'éléments
// {type: 'link', label, target, open_ext} ou {type: 'group', label, columns: [[éléments]]}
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
