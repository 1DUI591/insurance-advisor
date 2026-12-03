import { createRouter, createWebHistory } from 'vue-router'
import ChatView from '../views/ChatView.vue'
import DocumentView from '../views/DocumentView.vue'
import LoginView from '../views/LoginView.vue'
import OrderListView from '../views/OrderListView.vue'
import ProductDetailView from '../views/ProductDetailView.vue'
import ProductListView from '../views/ProductListView.vue'
import { useAuthStore } from '../stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    // 默认进入保险商城
    { path: '/', redirect: '/shop' },
    { path: '/chat', name: 'chat', component: ChatView, meta: { requiresAuth: true } },
    { path: '/shop', name: 'shop', component: ProductListView },
    { path: '/shop/:id', name: 'product-detail', component: ProductDetailView },
    { path: '/orders', name: 'orders', component: OrderListView, meta: { requiresAuth: true } },
    {
      path: '/documents',
      name: 'documents',
      component: DocumentView,
      meta: { requiresAuth: true },
    },
    { path: '/login', name: 'login', component: LoginView, meta: { public: true } },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.path === '/login' && auth.isAuthenticated) {
    return { path: '/shop' }
  }
  return true
})

export default router
