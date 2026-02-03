<template>
  <div class="app-container">
    <el-container>
      <el-aside width="220px" class="sidebar">
        <div class="logo">
          <el-icon :size="32" color="#667eea"><Food /></el-icon>
          <span class="logo-text">AI营养评估</span>
        </div>
        <el-menu
          :default-active="$route.path"
          router
          class="menu"
          background-color="#1a1a2e"
          text-color="#fff"
          active-text-color="#667eea"
        >
          <el-menu-item index="/">
            <el-icon><HomeFilled /></el-icon>
            <span>首页</span>
          </el-menu-item>
          <el-menu-item index="/upload">
            <el-icon><UploadFilled /></el-icon>
            <span>上传菜谱</span>
          </el-menu-item>
          <el-menu-item index="/analysis">
            <el-icon><DocumentChecked /></el-icon>
            <span>分析报告</span>
          </el-menu-item>
          <el-menu-item index="/prompts">
            <el-icon><EditPen /></el-icon>
            <span>提示词模板</span>
          </el-menu-item>
          <el-menu-item index="/ingredients">
            <el-icon><Food /></el-icon>
            <span>食材管理</span>
          </el-menu-item>
          <el-menu-item index="/dishes">
            <el-icon><Dish /></el-icon>
            <span>菜品库</span>
          </el-menu-item>
          <el-menu-item index="/dish-suggest">
            <el-icon><DishDot /></el-icon>
            <span>菜品建议</span>
          </el-menu-item>
          <el-menu-item index="/health-data">
            <el-icon><FirstAidKit /></el-icon>
            <span>健康数据</span>
          </el-menu-item>
          <el-menu-item index="/settings">
            <el-icon><Setting /></el-icon>
            <span>模型设置</span>
          </el-menu-item>
        </el-menu>
        <div class="sidebar-footer">
          <p>AI养老食堂菜谱评估</p>
          <p class="version">v1.0.0</p>
        </div>
      </el-aside>

      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useAppStore } from './stores/app'
import { Food, HomeFilled, UploadFilled, DocumentChecked, EditPen, Setting, Dish, DishDot, FirstAidKit } from '@element-plus/icons-vue'

const appStore = useAppStore()

onMounted(() => {
  appStore.fetchStats()
})
</script>

<style scoped>
.app-container { min-height: 100vh; }
.sidebar { background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%); min-height: 100vh; display: flex; flex-direction: column; }
.logo { padding: 24px 20px; display: flex; align-items: center; gap: 12px; border-bottom: 1px solid rgba(255,255,255,0.1); }
.logo-text { color: #fff; font-size: 18px; font-weight: 600; background: linear-gradient(90deg, #667eea, #764ba2); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.menu { flex: 1; border-right: none; padding-top: 16px; }
.menu :deep(.el-menu-item) { height: 50px; line-height: 50px; margin: 4px 12px; border-radius: 8px; }
.menu :deep(.el-menu-item:hover) { background-color: rgba(102, 126, 234, 0.1) !important; }
.menu :deep(.el-menu-item.is-active) { background: linear-gradient(90deg, rgba(102, 126, 234, 0.2), transparent) !important; }
.sidebar-footer { padding: 20px; text-align: center; color: rgba(255,255,255,0.5); font-size: 12px; border-top: 1px solid rgba(255,255,255,0.1); }
.sidebar-footer .version { margin-top: 4px; opacity: 0.7; }
.main-content { background: #f5f7fa; padding: 24px; min-height: 100vh; }
</style>
