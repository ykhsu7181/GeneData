import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/dashboard'
  },
  {
    path: '/dashboard',
    name: 'dashboard-home',
    component: () => import('../views/DashboardHomeView.vue')
  },
  {
    path: '/tools/codonw',
    name: 'tools-codonw',
    component: () => import('../views/CodonWTool.vue')
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/dashboard'
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

export default router
