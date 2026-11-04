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

// message d'un envoi de fichier refusé ; image : le fichier devait être une image
export function messageEnvoi (err, { image = false } = {}) {
  const status = err.response?.status
  if (status === 413) return image ? 'Cette image est trop volumineuse.' : 'Ce fichier est trop volumineux.'
  if (status === 400 && image) return 'Seules les images (png, jpg, gif, webp, svg) sont acceptées.'
  return image ? "L'image n'a pas pu être envoyée." : "Le fichier n'a pas pu être envoyé."
}

export default api
