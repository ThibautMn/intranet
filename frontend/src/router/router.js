import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '@/store/auth'
import Accueil from '@/modules/accueil/Accueil.vue'
import Login from '@/modules/auth/Login.vue'
import RetourOidc from '@/modules/auth/RetourOidc.vue'

// meta.connecte : route réservée aux utilisateurs connectés
// meta.groupes  : et membres d'au moins un de ces groupes (les admins passent toujours)
const routes = [
  { path: '/', name: 'accueil', component: Accueil },
  { path: '/login', name: 'login', component: Login },
  { path: '/auth', name: 'retour-oidc', component: RetourOidc }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.pret) await auth.reconnecte()

  if (to.name === 'login' && auth.estConnecte) return { name: 'accueil' }

  const groupes = to.meta.groupes
  if (!to.meta.connecte && !groupes) return true
  if (!auth.estConnecte) return { name: 'login', query: { retour: to.fullPath } }
  if (groupes && !groupes.some((groupe) => auth.estMembre(groupe))) return { name: 'accueil' }
  return true
})

export default router
