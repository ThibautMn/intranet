import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '@/store/auth'
import { titreOnglet } from '@/core/onglet'
import { tenteOidcSilencieux } from '@/core/oidc'
import Accueil from '@/modules/accueil/Accueil.vue'
import Annuaire from '@/modules/annuaire/Annuaire.vue'
import Login from '@/modules/auth/Login.vue'
import RetourOidc from '@/modules/auth/RetourOidc.vue'
import FichierVue from '@/modules/pages/FichierVue.vue'
import MesPages from '@/modules/pages/MesPages.vue'
import PagesOrphelines from '@/modules/pages/PagesOrphelines.vue'
import PageVue from '@/modules/pages/PageVue.vue'
import Recherche from '@/modules/recherche/Recherche.vue'

// chargée à la demande : l'éditeur visuel pèse lourd et ne sert qu'aux rédacteurs
const BreveEdition = () => import('@/modules/breves/BreveEdition.vue')
const PageEdition = () => import('@/modules/pages/PageEdition.vue')
const CapsulesGestion = () => import('@/modules/capsules/CapsulesGestion.vue')
const MenuEdition = () => import('@/modules/menu/MenuEdition.vue')

// toute route est réservée aux utilisateurs connectés, sauf :
// meta.public  : route ouverte à tous (connexion)
// meta.groupes  : réservée aux membres d'au moins un de ces groupes (les admins passent toujours)
// meta.admin    : réservée aux administrateurs (config.ADMIN_GROUPS côté back)
// meta.nu       : page sans bandeau
// meta.pleineLargeur : contenu sur toute la largeur de l'écran
// meta.titre    : titre de l'onglet (les pages fixent le leur une fois chargées)
const routes = [
  { path: '/', name: 'accueil', component: Accueil, meta: { titre: 'Accueil', pleineLargeur: true } },
  { path: '/login', name: 'login', component: Login, meta: { nu: true, public: true, titre: 'Connexion' } },
  { path: '/auth', name: 'retour-oidc', component: RetourOidc, meta: { nu: true, public: true, titre: 'Connexion' } },
  {
    path: '/recherche',
    name: 'recherche',
    component: Recherche,
    props: (route) => ({ q: String(route.query.q || '') }),
    meta: { titre: 'Recherche' }
  },
  {
    path: '/annuaire',
    name: 'annuaire',
    component: Annuaire,
    props: (route) => ({ s: route.query.s }),
    meta: { titre: 'Annuaire', pleineLargeur: true }
  },
  // anciens fils de brèves : toutes les brèves sont désormais sur l'accueil (favoris)
  { path: '/breves/:fil?', redirect: { name: 'accueil' } },
  { path: '/mes-pages', name: 'mes-pages', component: MesPages, meta: { titre: 'Mes pages' } },
  {
    path: '/pages-orphelines',
    name: 'pages-orphelines',
    component: PagesOrphelines,
    meta: { admin: true, titre: 'Pages orphelines' }
  },
  {
    path: '/capsules',
    name: 'capsules',
    component: CapsulesGestion,
    meta: { admin: true, titre: 'Capsules informatives' }
  },
  {
    path: '/edition/page/:slug?',
    name: 'edition-page',
    component: PageEdition,
    props: true,
    meta: { pleineLargeur: true }
  },
  {
    path: '/edition/breve/:id(\\d+)?',
    name: 'edition-breve',
    component: BreveEdition,
    props: true
  },
  {
    path: '/edition/menu',
    name: 'edition-menu',
    component: MenuEdition,
    meta: { titre: 'Modifier le menu' }
  },
  // fichier téléversé (static/upload/<chemin>) affiché dans le site
  { path: '/fichier/:chemin(.+)', name: 'fichier', component: FichierVue, props: true, meta: { titre: 'Fichier', pleineLargeur: true } },
  // en dernier : toute autre adresse à un seul segment est une page
  { path: '/:slug', name: 'page', component: PageVue, props: true }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior (to, from, position) {
    if (position) return position
    if (to.hash) return { el: to.hash, top: 50 }
    return { top: 0 }
  }
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.pret) await auth.reconnecte()

  if (to.name === 'login' && auth.estConnecte) return { name: 'accueil' }

  if (to.meta.public) return true
  if (!auth.estConnecte) {
    // visiteur déjà connecté à Échange : connexion automatique
    if (await tenteOidcSilencieux(to.fullPath)) return false
    return { name: 'login', query: { retour: to.fullPath } }
  }
  if (to.meta.admin && !auth.estAdmin) return { name: 'accueil' }
  const groupes = to.meta.groupes
  if (groupes && !groupes.some((groupe) => auth.estMembre(groupe))) return { name: 'accueil' }
  return true
})

router.afterEach((to) => {
  titreOnglet(to.meta.titre)
})

export default router
