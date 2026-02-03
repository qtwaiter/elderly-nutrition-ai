import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Upload from '../views/Upload.vue'
import Analysis from '../views/Analysis.vue'
import Settings from '../views/Settings.vue'
import PromptTemplates from '../views/PromptTemplates.vue'
import Ingredients from '../views/Ingredients.vue'
import Dishes from '../views/Dishes.vue'
import DishSuggest from '../views/DishSuggest.vue'
import HealthData from '../views/HealthData.vue'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: Home
  },
  {
    path: '/upload',
    name: 'Upload',
    component: Upload
  },
  {
    path: '/analysis',
    name: 'Analysis',
    component: Analysis
  },
  {
    path: '/settings',
    name: 'Settings',
    component: Settings
  },
  {
    path: '/prompts',
    name: 'PromptTemplates',
    component: PromptTemplates
  },
  {
    path: '/ingredients',
    name: 'Ingredients',
    component: Ingredients
  },
  {
    path: '/dishes',
    name: 'Dishes',
    component: Dishes
  },
  {
    path: '/dish-suggest',
    name: 'DishSuggest',
    component: DishSuggest
  },
  {
    path: '/health-data',
    name: 'HealthData',
    component: HealthData
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
