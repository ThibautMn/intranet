import { createRouter, createWebHistory } from 'vue-router'

import Accueil from '@/modules/accueil/Accueil.vue'

const routes = [
  { path: '/', name: 'accueil', component: Accueil }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
