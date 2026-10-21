import { defineStore } from 'pinia'

import api from '@/core/api'
import { autoriseOidcSilencieux } from '@/core/oidc'

// clé du jeton de session conservé dans le navigateur
const CLE = 'intranet:token'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: null,
    user: null,
    // vrai une fois la tentative de reconnexion du démarrage terminée
    pret: false
  }),
  getters: {
    estConnecte: (state) => state.user !== null,
    estAdmin: (state) => Boolean(state.user?.is_admin)
  },
  actions: {
    ouvre ({ token, userdata }) {
      this.token = token
      this.user = userdata
      localStorage.setItem(CLE, token)
      autoriseOidcSilencieux(true)
    },
    ferme () {
      this.token = null
      this.user = null
      localStorage.removeItem(CLE)
    },
    estMembre (groupe) {
      return this.estAdmin || Boolean(this.user?.groups.includes(groupe))
    },
    // restaure la session au chargement de l'application
    async reconnecte () {
      const token = localStorage.getItem(CLE)
      if (token) {
        try {
          const { data } = await api.post('/auth/reconnect', { token })
          this.ouvre(data)
        } catch (err) {
          // jeton refusé : on l'oublie ; serveur injoignable : on le garde
          if (err.response) this.ferme()
        }
      }
      this.pret = true
    },
    async connecte (login, passwd) {
      const { data } = await api.post('/auth/login', { login, passwd })
      this.ouvre(data)
    },
    async connecteOidc (code, verifier) {
      const { data } = await api.post('/auth/oidc/callback', { code, code_verifier: verifier })
      this.ouvre(data)
    },
    // retourne l'adresse de déconnexion d'Échange où envoyer le navigateur
    // (sans elle, on serait aussitôt reconnecté), null si OpenID est désactivé
    async deconnecte () {
      autoriseOidcSilencieux(false)
      try {
        const { data } = await api.post('/auth/logout')
        return data.url || null
      } catch (err) {
        return null
      } finally {
        this.ferme()
      }
    }
  }
})
