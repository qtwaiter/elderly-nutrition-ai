<template>
  <div class="home">
    <!-- 顶部欢迎区域 -->
    <div class="hero-section">
      <div class="hero-content">
        <div class="hero-badge">🏥 AI养老营养管理</div>
        <h1>智慧养老食堂营养评估系统</h1>
        <p class="hero-subtitle">
          基于大语言模型，为养老机构提供科学的膳食营养分析与优化建议
        </p>
        <div class="hero-actions">
          <el-button type="primary" size="large" @click="$router.push('/upload')" class="hero-btn primary">
            <el-icon><UploadFilled /></el-icon>
            立即分析菜谱
          </el-button>
          <el-button size="large" @click="$router.push('/health-data')" class="hero-btn secondary">
            <el-icon><DataAnalysis /></el-icon>
            查看健康数据
          </el-button>
        </div>
      </div>
      <div class="hero-decoration">
        <div class="floating-card card-1">
          <el-icon :size="24"><Food /></el-icon>
          <span>{{ appStore.stats.ingredients_count || 0 }}种食材</span>
        </div>
        <div class="floating-card card-2">
          <el-icon :size="24"><Dish /></el-icon>
          <span>{{ dishesTotal || 0 }}道菜品</span>
        </div>
        <div class="floating-card card-3">
          <el-icon :size="24"><TrendCharts /></el-icon>
          <span>智能分析</span>
        </div>
      </div>
    </div>

    <!-- 实时数据统计 -->
    <div class="stats-grid">
      <el-row :gutter="20">
        <el-col :xs="12" :sm="6">
          <div class="stat-card gradient-blue">
            <div class="stat-icon">
              <el-icon :size="32"><Food /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ appStore.stats.ingredients_count }}</div>
              <div class="stat-label">可用食材</div>
              <div class="stat-trend up">
                <el-icon><Top /></el-icon>
                持续更新
              </div>
            </div>
          </div>
        </el-col>
        <el-col :xs="12" :sm="6">
          <div class="stat-card gradient-purple">
            <div class="stat-icon">
              <el-icon :size="32"><UserFilled /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ healthSummary.total_elderly || '--' }}</div>
              <div class="stat-label">在院老人</div>
              <div class="stat-meta">平均{{ healthSummary.average_age || '--'}}岁</div>
            </div>
          </div>
        </el-col>
        <el-col :xs="12" :sm="6">
          <div class="stat-card gradient-orange">
            <div class="stat-icon">
              <el-icon :size="32"><FirstAidKit /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ healthSummary.top_diseases?.length || '--' }}</div>
              <div class="stat-label">主要慢病</div>
              <div class="stat-meta">{{ healthSummary.high_risk_diseases || 0 }}项高风险</div>
            </div>
          </div>
        </el-col>
        <el-col :xs="12" :sm="6">
          <div class="stat-card gradient-pink">
            <div class="stat-icon">
              <el-icon :size="32"><Dish /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ dishesTotal || 0 }}</div>
              <div class="stat-label">菜品库</div>
              <div class="stat-trend">
                <el-icon><View /></el-icon>
                6大分类
              </div>
            </div>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- 主要内容区 -->
    <el-row :gutter="24" class="main-content">
      <!-- 左侧栏：健康数据概览 -->
      <el-col :xs="24" :lg="14">
        <!-- 慢性病分布 -->
        <el-card class="content-card disease-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <div class="card-title">
                <el-icon color="#f56c6c"><WarningFilled /></el-icon>
                <span>主要慢性病分布</span>
              </div>
              <el-tag type="danger" size="small">实时数据</el-tag>
            </div>
          </template>
          <div class="disease-list">
            <div 
              v-for="(disease, index) in healthSummary.top_diseases" 
              :key="disease.name"
              class="disease-item"
            >
              <div class="disease-info">
                <span class="disease-name">{{ disease.name }}</span>
                <span class="disease-count">{{ disease.count }}人</span>
              </div>
              <el-progress 
                :percentage="disease.percentage" 
                :stroke-width="10"
                :color="getDiseaseColor(index)"
                :format="(p) => p + '%'"
              />
            </div>
          </div>
        </el-card>

        <!-- 营养挑战提醒 -->
        <el-card class="content-card alert-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <div class="card-title">
                <el-icon color="#e6a23c"><Warning /></el-icon>
                <span>重点营养挑战</span>
              </div>
            </div>
          </template>
          <div class="challenge-list">
            <div class="challenge-item" v-for="(item, index) in nutritionChallenges" :key="index">
              <div class="challenge-priority" :class="'priority-' + getPriorityClass(index)">
                {{ index + 1 }}
              </div>
              <div class="challenge-content">
                <div class="challenge-title">{{ item.challenge }}</div>
                <div class="challenge-population">{{ item.affected_population }}</div>
              </div>
              <el-tag :type="getPriorityType(item.priority)" size="small">
                {{ item.priority }}
              </el-tag>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧栏：快捷功能 -->
      <el-col :xs="24" :lg="10">
        <!-- 快捷入口 -->
        <el-card class="content-card quick-actions" shadow="hover">
          <template #header>
            <div class="card-header">
              <div class="card-title">
                <el-icon color="#409eff"><Grid /></el-icon>
                <span>快捷功能</span>
              </div>
            </div>
          </template>
          <div class="action-grid">
            <div class="action-item" @click="$router.push('/upload')">
              <div class="action-icon upload">
                <el-icon :size="28"><UploadFilled /></el-icon>
              </div>
              <div class="action-text">
                <div class="action-title">上传菜谱</div>
                <div class="action-desc">分析营养风险</div>
              </div>
            </div>
            <div class="action-item" @click="$router.push('/health-data')">
              <div class="action-icon health">
                <el-icon :size="28"><FirstAidKit /></el-icon>
              </div>
              <div class="action-text">
                <div class="action-title">健康数据</div>
                <div class="action-desc">管理统计数据</div>
              </div>
            </div>
            <div class="action-item" @click="$router.push('/ingredients')">
              <div class="action-icon ingredients">
                <el-icon :size="28"><Food /></el-icon>
              </div>
              <div class="action-text">
                <div class="action-title">食材管理</div>
                <div class="action-desc">{{ appStore.stats.ingredients_count || 0 }}种食材</div>
              </div>
            </div>
            <div class="action-item" @click="$router.push('/dishes')">
              <div class="action-icon dishes">
                <el-icon :size="28"><Dish /></el-icon>
              </div>
              <div class="action-text">
                <div class="action-title">菜品库</div>
                <div class="action-desc">{{ dishesTotal || 0 }}道菜品</div>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 膳食指南 -->
        <el-card class="content-card guidelines-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <div class="card-title">
                <el-icon color="#67c23a"><DishDot /></el-icon>
                <span>膳食指南</span>
              </div>
            </div>
          </template>
          <div class="guidelines-grid">
            <div class="guideline-item">
              <div class="guideline-icon sodium">
                <el-icon><Warning /></el-icon>
              </div>
              <div class="guideline-content">
                <div class="guideline-value">{{ healthSummary.dietary_guidelines?.sodium_limit || '5g' }}</div>
                <div class="guideline-label">每日钠盐限制</div>
              </div>
            </div>
            <div class="guideline-item">
              <div class="guideline-icon sugar">
                <el-icon><Sugar /></el-icon>
              </div>
              <div class="guideline-content">
                <div class="guideline-value">{{ healthSummary.dietary_guidelines?.sugar_limit || '25g' }}</div>
                <div class="guideline-label">每日糖分限制</div>
              </div>
            </div>
            <div class="guideline-item">
              <div class="guideline-icon protein">
                <el-icon><Food /></el-icon>
              </div>
              <div class="guideline-content">
                <div class="guideline-value">{{ healthSummary.dietary_guidelines?.protein_target || '60-80g' }}</div>
                <div class="guideline-label">蛋白质目标</div>
              </div>
            </div>
            <div class="guideline-item">
              <div class="guideline-icon calcium">
                <el-icon><ColdDrink /></el-icon>
              </div>
              <div class="guideline-content">
                <div class="guideline-value">{{ healthSummary.dietary_guidelines?.calcium_target || '800mg' }}</div>
                <div class="guideline-label">钙摄入目标</div>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 菜品分类统计 -->
        <el-card class="content-card category-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <div class="card-title">
                <el-icon color="#909399"><Grid /></el-icon>
                <span>菜品分类</span>
              </div>
            </div>
          </template>
          <div class="category-list">
            <div class="category-item" v-for="cat in dishCategories" :key="cat.name">
              <div class="category-icon" :style="{ background: cat.color }">
                <el-icon><component :is="cat.icon" /></el-icon>
              </div>
              <div class="category-info">
                <div class="category-name">{{ cat.name }}</div>
                <div class="category-count">{{ cat.count }}道</div>
              </div>
              <el-progress 
                :percentage="dishesTotal > 0 ? (cat.count / dishesTotal * 100).toFixed(0) : 0" 
                :stroke-width="6"
                :color="cat.color"
                :show-text="false"
              />
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 底部功能特性 -->
    <div class="features-section">
      <h2 class="section-title">系统功能</h2>
      <el-row :gutter="20">
        <el-col :xs="24" :sm="12" :md="6" v-for="feature in features" :key="feature.title">
          <div class="feature-card">
            <div class="feature-icon" :style="{ background: feature.gradient }">
              <el-icon :size="28"><component :is="feature.icon" /></el-icon>
            </div>
            <h3>{{ feature.title }}</h3>
            <p>{{ feature.desc }}</p>
          </div>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAppStore } from '../stores/app'
import {
  UploadFilled, DataAnalysis, Food, Dish, TrendCharts,
  UserFilled, FirstAidKit, View, WarningFilled, Warning,
  Grid, DishDot, Sugar, ColdDrink, Bowl, Coffee, Apple,
  Chicken, Cpu, Document, Download, HomeFilled,
  Top
} from '@element-plus/icons-vue'

const appStore = useAppStore()

// 健康数据摘要
const healthSummary = ref({
  total_elderly: 0,
  average_age: 0,
  high_risk_diseases: 0,
  top_diseases: [],
  dietary_guidelines: {}
})

// 营养挑战
const nutritionChallenges = ref([])

// 菜品分类
const dishCategories = ref([
  { name: '主食类', count: 0, color: '#67c23a', icon: 'Bowl' },
  { name: '汤品类', count: 0, color: '#e6a23c', icon: 'Coffee' },
  { name: '素菜类', count: 0, color: '#409eff', icon: 'Apple' },
  { name: '半荤类', count: 0, color: '#909399', icon: 'Dish' },
  { name: '荤菜类', count: 0, color: '#f56c6c', icon: 'Chicken' },
  { name: '员工餐套餐', count: 0, color: '#b37feb', icon: 'Box' }
])

// 菜品总数
const dishesTotal = ref(0)

// 食材数量（使用 store 中的数据）
const ingredientsCount = ref(0)

// 功能特性
const features = [
  {
    title: '智能分析',
    desc: '基于大模型自动识别营养风险，提供针对性建议',
    icon: 'Cpu',
    gradient: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)'
  },
  {
    title: '多格式支持',
    desc: '支持Excel、Word、Markdown等多种文件格式',
    icon: 'Document',
    gradient: 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)'
  },
  {
    title: '个性化推荐',
    desc: '根据老人健康数据提供定制化膳食建议',
    icon: 'UserFilled',
    gradient: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)'
  },
  {
    title: '报告导出',
    desc: '支持Markdown、Word、PDF多种格式导出',
    icon: 'Download',
    gradient: 'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)'
  }
]

// 获取健康数据摘要
const fetchHealthSummary = async () => {
  try {
    const response = await fetch('/api/health-data/summary')
    const data = await response.json()
    if (data.success) {
      healthSummary.value = data.data
    }
  } catch (error) {
    console.error('获取健康数据失败:', error)
  }
}

// 获取营养挑战
const fetchNutritionChallenges = async () => {
  try {
    const response = await fetch('/api/health-data/')
    const data = await response.json()
    if (data.success) {
      nutritionChallenges.value = (data.data.key_nutrition_challenges || []).slice(0, 4)
    }
  } catch (error) {
    console.error('获取营养挑战失败:', error)
  }
}

// 获取菜品分类数据
const fetchDishCategories = async () => {
  try {
    const response = await fetch('/api/dishes/stats')
    const data = await response.json()
    if (data.success) {
      const stats = data.data
      dishesTotal.value = stats.total || 0
      
      // 更新分类数量
      const categoryMap = {}
      if (stats.categories) {
        stats.categories.forEach(cat => {
          categoryMap[cat.name] = cat.count
        })
      }
      
      dishCategories.value = dishCategories.value.map(cat => ({
        ...cat,
        count: categoryMap[cat.name] || 0
      }))
    }
  } catch (error) {
    console.error('获取菜品数据失败:', error)
  }
}

// 辅助函数
const getDiseaseColor = (index) => {
  const colors = ['#f56c6c', '#e6a23c', '#409eff', '#67c23a', '#909399']
  return colors[index % colors.length]
}

const getPriorityClass = (index) => {
  if (index === 0) return 'high'
  if (index === 1) return 'medium'
  return 'low'
}

const getPriorityType = (priority) => {
  if (priority === '最高') return 'danger'
  if (priority === '高') return 'warning'
  return 'info'
}

onMounted(() => {
  appStore.fetchStats()
  fetchHealthSummary()
  fetchNutritionChallenges()
  fetchDishCategories()
})
</script>

<style scoped>
.home {
  max-width: 1400px;
  margin: 0 auto;
}

/* Hero区域 */
.hero-section {
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
  border-radius: 20px;
  padding: 48px;
  margin-bottom: 24px;
  position: relative;
  overflow: hidden;
  color: white;
}

.hero-content {
  position: relative;
  z-index: 2;
}

.hero-badge {
  display: inline-block;
  background: rgba(102, 126, 234, 0.2);
  border: 1px solid rgba(102, 126, 234, 0.5);
  padding: 6px 16px;
  border-radius: 20px;
  font-size: 14px;
  margin-bottom: 16px;
}

.hero-section h1 {
  font-size: 42px;
  font-weight: 700;
  margin-bottom: 16px;
  background: linear-gradient(90deg, #667eea, #764ba2, #f093fb);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.hero-subtitle {
  font-size: 18px;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 32px;
  max-width: 600px;
  line-height: 1.6;
}

.hero-actions {
  display: flex;
  gap: 16px;
}

.hero-btn {
  padding: 14px 32px;
  border-radius: 12px;
  font-size: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.hero-btn.primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  color: white;
}

.hero-btn.primary:hover {
  background: linear-gradient(135deg, #5a6fd6 0%, #6a4190 100%);
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
}

.hero-btn.secondary {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: white;
}

.hero-btn.secondary:hover {
  background: rgba(255, 255, 255, 0.2);
}

.hero-decoration {
  position: absolute;
  right: 48px;
  top: 50%;
  transform: translateY(-50%);
  z-index: 1;
}

.floating-card {
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.2);
  padding: 16px 24px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  animation: float 3s ease-in-out infinite;
}

.floating-card.card-1 { animation-delay: 0s; }
.floating-card.card-2 { animation-delay: 0.5s; }
.floating-card.card-3 { animation-delay: 1s; }

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

.floating-card span {
  font-size: 14px;
  color: white;
}

/* 统计卡片 */
.stats-grid {
  margin-bottom: 24px;
}

.stat-card {
  background: white;
  border-radius: 16px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
  transition: all 0.3s ease;
}

.stat-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.1);
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.gradient-blue .stat-icon {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.gradient-purple .stat-icon {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.gradient-orange .stat-icon {
  background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 100%);
}

.gradient-pink .stat-icon {
  background: linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%);
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #333;
  line-height: 1.2;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
}

.stat-trend {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #67c23a;
  margin-top: 4px;
}

.stat-meta {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

/* 主内容区 */
.main-content {
  margin-bottom: 24px;
}

.content-card {
  border-radius: 16px;
  margin-bottom: 20px;
  border: none;
}

.content-card :deep(.el-card__header) {
  padding: 16px 20px;
  border-bottom: 1px solid #f0f0f0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #333;
}

/* 慢性病列表 */
.disease-list {
  padding: 8px 0;
}

.disease-item {
  padding: 12px 0;
  border-bottom: 1px solid #f5f5f5;
}

.disease-item:last-child {
  border-bottom: none;
}

.disease-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.disease-name {
  font-weight: 500;
  color: #333;
}

.disease-count {
  color: #909399;
  font-size: 13px;
}

/* 营养挑战 */
.challenge-list {
  padding: 8px 0;
}

.challenge-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid #f5f5f5;
}

.challenge-item:last-child {
  border-bottom: none;
}

.challenge-priority {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  color: white;
}

.challenge-priority.priority-high {
  background: linear-gradient(135deg, #f56c6c 0%, #f23c3c 100%);
}

.challenge-priority.priority-medium {
  background: linear-gradient(135deg, #e6a23c 0%, #d49a0b 100%);
}

.challenge-priority.priority-low {
  background: linear-gradient(135deg, #909399 0%, #6b6b6b 100%);
}

.challenge-content {
  flex: 1;
}

.challenge-title {
  font-weight: 500;
  color: #333;
  font-size: 14px;
}

.challenge-population {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

/* 快捷功能 */
.action-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  padding: 8px 0;
}

.action-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: #f8f9fa;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.action-item:hover {
  background: #f0f2f5;
  transform: translateX(5px);
}

.action-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.action-icon.upload {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.action-icon.health {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.action-icon.ingredients {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.action-icon.dishes {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.action-title {
  font-weight: 600;
  color: #333;
  font-size: 14px;
}

.action-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

/* 膳食指南 */
.guidelines-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  padding: 8px 0;
}

.guideline-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 12px;
}

.guideline-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.guideline-icon.sodium {
  background: linear-gradient(135deg, #f56c6c 0%, #f23c3c 100%);
}

.guideline-icon.sugar {
  background: linear-gradient(135deg, #e6a23c 0%, #d49a0b 100%);
}

.guideline-icon.protein {
  background: linear-gradient(135deg, #409eff 0%, #2b7cd9 100%);
}

.guideline-icon.calcium {
  background: linear-gradient(135deg, #67c23a 0%, #4fa820 100%);
}

.guideline-value {
  font-size: 18px;
  font-weight: 600;
  color: #333;
}

.guideline-label {
  font-size: 12px;
  color: #909399;
}

/* 菜品分类 */
.category-list {
  padding: 8px 0;
}

.category-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px solid #f5f5f5;
}

.category-item:last-child {
  border-bottom: none;
}

.category-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.category-info {
  width: 80px;
}

.category-name {
  font-weight: 500;
  color: #333;
  font-size: 14px;
}

.category-count {
  font-size: 12px;
  color: #909399;
}

.category-item .el-progress {
  flex: 1;
}

/* 功能特性 */
.features-section {
  background: white;
  border-radius: 20px;
  padding: 32px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
}

.section-title {
  text-align: center;
  font-size: 24px;
  font-weight: 600;
  color: #333;
  margin-bottom: 32px;
}

.feature-card {
  text-align: center;
  padding: 32px 24px;
  border-radius: 16px;
  background: #f8f9fa;
  transition: all 0.3s ease;
}

.feature-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.1);
}

.feature-icon {
  width: 64px;
  height: 64px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 16px;
  color: white;
}

.feature-card h3 {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin-bottom: 8px;
}

.feature-card p {
  font-size: 14px;
  color: #909399;
  line-height: 1.6;
}

/* 响应式 */
@media (max-width: 1200px) {
  .hero-decoration {
    display: none;
  }
}

@media (max-width: 768px) {
  .hero-section {
    padding: 32px 24px;
  }
  
  .hero-section h1 {
    font-size: 28px;
  }
  
  .hero-subtitle {
    font-size: 14px;
  }
  
  .hero-actions {
    flex-direction: column;
  }
  
  .hero-btn {
    width: 100%;
    justify-content: center;
  }
  
  .stats-grid .el-col {
    margin-bottom: 12px;
  }
}
</style>
