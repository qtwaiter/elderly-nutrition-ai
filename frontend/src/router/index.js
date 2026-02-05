import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: { public: true }
  },
  {
    path: '/',
    name: 'Home',
    component: () => import('../views/Home.vue')
  },
  {
    path: '/upload',
    name: 'Upload',
    component: () => import('../views/Upload.vue')
  },
  {
    path: '/analysis',
    name: 'Analysis',
    component: () => import('../views/Analysis.vue')
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('../views/Settings.vue')
  },
  {
    path: '/prompts',
    name: 'PromptTemplates',
    component: () => import('../views/PromptTemplates.vue')
  },
  {
    path: '/ingredients',
    name: 'Ingredients',
    component: () => import('../views/Ingredients.vue')
  },
  {
    path: '/dishes',
    name: 'Dishes',
    component: () => import('../views/Dishes.vue')
  },
  {
    path: '/dish-suggest',
    name: 'DishSuggest',
    component: () => import('../views/DishSuggest.vue')
  },
  {
    path: '/health-data',
    name: 'HealthData',
    component: () => import('../views/HealthData.vue')
  },
  {
    path: '/users',
    name: 'UserManagement',
    component: () => import('../views/UserManagement.vue'),
    meta: { requireAdmin: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach(async (to, from, next) => {
  const userStore = useUserStore()
  
  // 初始化认证状态
  userStore.init()
  
  // 检查是否需要登录
  const isPublicRoute = to.meta?.public
  const isLoggedIn = userStore.isLoggedIn
  
  if (!isPublicRoute && !isLoggedIn) {
    // 尝试从本地存储恢复登录状态
    const restored = await userStore.checkAuth()
    if (!restored) {
      return next('/login')
    }
  }
  
  // 检查是否需要管理员权限
  if (to.meta?.requireAdmin && !userStore.isAdmin) {
    return next('/')
  }
  
  // 已登录用户访问登录页，重定向到首页
  if (to.path === '/login' && isLoggedIn) {
    return next('/')
  }
  
  next()
})

export default router
