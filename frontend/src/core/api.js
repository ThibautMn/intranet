import axios from 'axios'

import { SERVER } from '@/config'
import { useAuthStore } from '@/store/auth'

// Instance axios partagée pour tous les appels à l'API back-end
const api = axios.create({ baseURL: SERVER })

// ajoute le jeton de session à chaque requête
api.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) config.headers.token = auth.token
  return config
})

// session expirée ou fermée côté serveur : on l'oublie côté navigateur
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) useAuthStore().ferme()
    return Promise.reject(error)
  }
)

// envoie un fichier (champ « fichier ») en multipart ; options : celles d'axios
// (onUploadProgress…) ; renvoie les données de la réponse
export async function envoieFichier (url, fichier, options) {
  const donnees = new FormData()
  donnees.append('fichier', fichier)
  const { data } = await api.post(url, donnees, options)
  return data
}

export default api
