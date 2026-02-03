<template>
  <div class="dish-suggest">
    <div class="page-header">
      <h1>🍳 智能菜品建议</h1>
      <p class="subtitle">根据食材和需求智能推荐菜品</p>
    </div>

    <!-- 标签页切换 -->
    <el-tabs v-model="activeTab" class="suggest-tabs">
      <!-- 食材推荐Tab -->
      <el-tab-pane label="📝 按食材推荐" name="ingredients">
        <div class="tab-content">
          <el-card class="input-card">
            <template #header>
              <div class="card-header">
                <span>输入可用食材</span>
                <el-button size="small" @click="clearIngredients">清空</el-button>
              </div>
            </template>
            
            <el-form label-position="top">
              <el-form-item label="食材列表（用逗号或回车分隔）">
                <el-select
                  v-model="selectedIngredients"
                  multiple
                  filterable
                  allow-create
                  default-first-option
                  placeholder="选择或输入食材..."
                  style="width: 100%"
                  @change="onIngredientsChange"
                >
                  <el-option
                    v-for="ing in availableIngredients"
                    :key="ing"
                    :label="ing"
                    :value="ing"
                  />
                </el-select>
              </el-form-item>

              <el-form-item label="菜品分类">
                <el-select v-model="selectedCategory" placeholder="全部分类" clearable style="width: 200px">
                  <el-option label="全部分类" value="" />
                  <el-option label="主食类" value="main" />
                  <el-option label="汤品类" value="soup" />
                  <el-option label="素菜类" value="vegetable" />
                  <el-option label="半荤类" value="half_meat" />
                  <el-option label="荤菜类" value="meat" />
                  <el-option label="员工餐套餐" value="set_meal" />
                </el-select>
              </el-form-item>

              <el-form-item>
                <el-button type="primary" @click="searchByIngredients" :loading="loading">
                  🔍 查询菜品库
                </el-button>
                <el-button 
                  type="warning" 
                  @click="generateByIngredients" 
                  :loading="generating"
                  :disabled="selectedIngredients.length === 0"
                >
                  🤖 AI生成新菜品
                </el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- AI解析结果显示 -->
          <div v-if="ingredientAnalysis && Object.keys(ingredientAnalysis).length > 0" class="analysis-result">
            <h4>🔍 AI食材解析结果</h4>
            <div class="analysis-tags">
              <el-tag 
                v-for="(categories, ingredient) in ingredientAnalysis" 
                :key="ingredient"
                type="info"
                class="analysis-tag"
              >
                <strong>{{ ingredient }}</strong> → {{ categories.join(', ') }}
              </el-tag>
            </div>
          </div>

          <!-- 查询结果 -->
          <div v-if="matchedDishes && matchedDishes.length > 0" class="results-section">
            <h3>
              📋 菜品库匹配结果 
              <span class="count">({{ matchedDishes.length }} 道)</span>
            </h3>
            <div class="dish-grid">
              <el-card 
                v-for="(dish, index) in matchedDishes" 
                :key="index" 
                class="dish-card"
                :class="getTagClass(dish.tags)"
              >
                <template #header>
                  <div class="dish-card-header">
                    <span class="dish-name">{{ dish.name || '未知菜品' }}</span>
                    <el-tag :type="getTagType(dish.tags)" size="small">
                      {{ getTagLabel(dish.tags) }}
                    </el-tag>
                  </div>
                </template>
                <p class="dish-category">{{ dish.category_name || '未分类' }}</p>
                <p class="dish-description">{{ dish.description || '' }}</p>
                <div class="match-score" v-if="dish.match_score !== undefined">
                  <el-progress 
                    :percentage="Math.round(dish.match_score * 100)" 
                    :status="dish.match_score > 0.7 ? 'success' : dish.match_score > 0.4 ? 'warning' : 'exception'"
                  />
                </div>
              </el-card>
            </div>
          </div>

          <el-empty v-else-if="searched && matchedDishes.length === 0" description="未找到匹配的菜品">
            <template #description>
              <p>菜品库中没有找到合适的菜品</p>
              <el-button type="primary" @click="generateByIngredients">
                🤖 使用AI生成新菜品
              </el-button>
            </template>
          </el-empty>

          <!-- AI生成的菜品建议（多个） -->
          <div v-if="generatedDishes && generatedDishes.length > 0" class="results-section">
            <h3>
              🤖 AI生成的菜品建议 
              <span class="count">({{ generatedDishes.length }} 道)</span>
            </h3>
            <div class="dish-grid">
              <el-card 
                v-for="(dish, index) in generatedDishes" 
                :key="index" 
                class="dish-card generated-dish-card"
              >
                <template #header>
                  <div class="dish-card-header">
                    <span class="dish-name">{{ dish.name || '未知菜品' }}</span>
                    <el-tag :type="getTagType(dish.tags)" size="small">
                      {{ getTagLabel(dish.tags) }}
                    </el-tag>
                  </div>
                </template>
                <p class="dish-category">{{ getCategoryLabel(dish.category) }}</p>
                <p class="dish-description">{{ dish.description || '' }}</p>
                <div class="dish-actions">
                  <el-button 
                    type="primary" 
                    size="small"
                    @click="saveDish(dish)"
                    :loading="saving && savingDishIndex === index"
                  >
                    💾 保存此菜品
                  </el-button>
                  <el-button 
                    size="small"
                    @click="editDish(dish)"
                  >
                    ✏️ 编辑
                  </el-button>
                </div>
              </el-card>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <!-- 文本分析Tab -->
      <el-tab-pane label="💬 需求描述" name="text">
        <div class="tab-content">
          <el-card class="input-card">
            <template #header>
              <span>描述您的需求</span>
            </template>
            
            <el-form label-position="top">
              <el-form-item label="需求描述">
                <el-input
                  v-model="userText"
                  type="textarea"
                  :rows="4"
                  placeholder="例如：今天想吃清淡的汤，适合高血压老人..."
                />
              </el-form-item>

              <el-form-item>
                <el-button type="primary" @click="analyzeText" :loading="analyzing">
                  🔍 分析并推荐
                </el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- AI分析结果 -->
          <div v-if="textAiAnalysis" class="ai-analysis-result">
            <h4>🔍 AI分析结果</h4>
            <p class="analysis-text">{{ textAiAnalysis }}</p>
            <div v-if="healthNotes" class="health-notes">
              <el-tag type="warning" size="small">健康建议：{{ healthNotes }}</el-tag>
            </div>
          </div>

          <!-- 分析结果 -->
          <div v-if="textSuggestions.length > 0" class="results-section">
            <h3>
              📋 推荐菜品 
              <span class="count">({{ textSuggestions.length }} 道)</span>
            </h3>
            <div class="dish-grid">
              <el-card 
                v-for="(dish, index) in textSuggestions" 
                :key="index" 
                class="dish-card"
                :class="getTagClass(dish.tags)"
              >
                <template #header>
                  <div class="dish-card-header">
                    <span class="dish-name">{{ dish.name }}</span>
                    <el-tag :type="getTagType(dish.tags)" size="small">
                      {{ getTagLabel(dish.tags) }}
                    </el-tag>
                  </div>
                </template>
                <p class="dish-category">{{ dish.category_name }}</p>
                <p class="dish-description">{{ dish.description }}</p>
                <div class="relevance-score">
                  <span>相关度：</span>
                  <el-rate v-model="dish.relevance_score" disabled :max="3" />
                </div>
              </el-card>
            </div>
          </div>

          <!-- 推荐不足时显示AI生成 -->
          <div v-if="needAiSuggestion" class="ai-suggestion-section">
            <el-empty description="未找到足够匹配的菜品">
              <template #description>
                <p>菜品库中没有找到完全合适的菜品</p>
                <el-button type="warning" @click="generateFromText" :loading="generatingFromText">
                  🤖 根据需求AI生成新菜品
                </el-button>
              </template>
            </el-empty>
          </div>

          <!-- AI根据文本需求生成的菜品 -->
          <div v-if="textGeneratedDishes && textGeneratedDishes.length > 0" class="results-section">
            <h3>
              🤖 AI根据需求生成的菜品 
              <span class="count">({{ textGeneratedDishes.length }} 道)</span>
            </h3>
            <div class="dish-grid">
              <el-card 
                v-for="(dish, index) in textGeneratedDishes" 
                :key="index" 
                class="dish-card generated-dish-card"
              >
                <template #header>
                  <div class="dish-card-header">
                    <span class="dish-name">{{ dish.name || '未知菜品' }}</span>
                    <el-tag :type="getTagType(dish.tags)" size="small">
                      {{ getTagLabel(dish.tags) }}
                    </el-tag>
                  </div>
                </template>
                <p class="dish-category">{{ getCategoryLabel(dish.category) }}</p>
                <p class="dish-description">{{ dish.description || '' }}</p>
                <div class="dish-actions">
                  <el-button 
                    type="primary" 
                    size="small"
                    @click="saveDish(dish)"
                    :loading="saving"
                  >
                    💾 保存此菜品
                  </el-button>
                  <el-button 
                    size="small"
                    @click="editDish(dish)"
                  >
                    ✏️ 编辑
                  </el-button>
                </div>
              </el-card>
            </div>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- AI生成结果弹窗 -->
    <el-dialog
      v-model="showGenerateDialog"
      title="🤖 AI生成的菜品"
      width="600px"
      :close-on-click-modal="false"
    >
      <div v-if="generatedDish" class="generated-dish">
        <el-form label-position="top">
          <el-form-item label="菜品名称">
            <el-input v-model="generatedDish.name" />
          </el-form-item>
          
          <el-form-item label="分类">
            <el-select v-model="generatedDish.category" style="width: 100%">
              <el-option label="主食类" value="main" />
              <el-option label="汤品类" value="soup" />
              <el-option label="素菜类" value="vegetable" />
              <el-option label="半荤类" value="half_meat" />
              <el-option label="荤菜类" value="meat" />
              <el-option label="员工餐套餐" value="set_meal" />
            </el-select>
          </el-form-item>
          
          <el-form-item label="标签">
            <el-select v-model="generatedDish.tags" multiple style="width: 100%">
              <el-option label="推荐" value="recommended" />
              <el-option label="适量" value="moderate" />
              <el-option label="限制" value="limited" />
              <el-option label="不建议" value="not_recommended" />
            </el-select>
          </el-form-item>
          
          <el-form-item label="描述">
            <el-input v-model="generatedDish.description" type="textarea" :rows="3" />
          </el-form-item>
        </el-form>
      </div>
      
      <template #footer>
        <el-button @click="showGenerateDialog = false">取消</el-button>
        <el-button type="primary" @click="saveGeneratedDish" :loading="saving">
          💾 保存到菜品库
        </el-button>
      </template>
    </el-dialog>

    <!-- 提示消息 -->
    <el-message ref="messageRef" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

const activeTab = ref('ingredients')
const loading = ref(false)
const generating = ref(false)
const analyzing = ref(false)
const saving = ref(false)
const savingDishIndex = ref(-1)
const searched = ref(false)
const ingredientAnalysis = ref(null)

// 食材相关
const selectedIngredients = ref([])
const selectedCategory = ref('')
const availableIngredients = ref([])
const matchedDishes = ref([])
const generatedDishes = ref([])  // AI生成的多个菜品建议
const generatedDish = ref(null)  // AI生成的单个菜品
const editingDish = ref(null)  // 正在编辑的菜品
const showGenerateDialog = ref(false)  // 显示生成菜品编辑对话框

// 文本相关
const userText = ref('')
const textSuggestions = ref([])
const textAiAnalysis = ref('')  // AI分析文本
const healthNotes = ref('')  // 健康建议
const needAiSuggestion = ref(false)  // 是否需要AI生成
const textGeneratedDishes = ref([])  // 根据文本生成的菜品
const generatingFromText = ref(false)  // 从文本生成时的加载状态

// 安全格式化函数
const formatValue = (value) => {
  if (value === null || value === undefined) return ''
  if (typeof value === 'string') return value
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

// 获取食材分类
const fetchIngredients = async () => {
  try {
    const response = await fetch('/api/ingredients/categories')
    const data = await response.json()
    if (data.success) {
      // 获取所有食材
      const allResponse = await fetch('/api/ingredients/all')
      const allData = await allResponse.json()
      if (allData.success) {
        availableIngredients.value = allData.data.map(i => i.name)
      }
    }
  } catch (error) {
    console.error('获取食材列表失败:', error)
  }
}

onMounted(() => {
  fetchIngredients()
})

// 食材变化时清空搜索结果
const onIngredientsChange = () => {
  matchedDishes.value = []
  searched.value = false
}

// 清空输入
const clearIngredients = () => {
  selectedIngredients.value = []
  matchedDishes.value = []
  searched.value = false
}

// 按食材查询（使用AI语义分析）
const searchByIngredients = async () => {
  if (selectedIngredients.value.length === 0) {
    ElMessage.warning('请先选择或输入食材')
    return
  }

  loading.value = true
  searched.value = true

  try {
    const response = await fetch('/api/dishes/suggest/by-ingredients', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ingredients: selectedIngredients.value,
        category: selectedCategory.value || null,
        max_results: 10
      })
    })

    const data = await response.json()

    if (data.success) {
      matchedDishes.value = data.data.matched_dishes
      
      // 保存AI解析结果
      ingredientAnalysis.value = data.data.ingredient_analysis || null
      
      // 显示AI解析结果到控制台
      console.log('AI食材解析结果:', ingredientAnalysis.value)
      
      if (matchedDishes.value.length === 0) {
        ElMessage.info('未找到匹配的菜品，尝试AI生成？')
      } else {
        ElMessage.success(`找到 ${matchedDishes.value.length} 道匹配菜品`)
      }
    } else {
      ElMessage.error(data.error || '查询失败')
    }
  } catch (error) {
    ElMessage.error('查询失败: ' + error.message)
  } finally {
    loading.value = false
  }
}

// AI生成菜品
const generateByIngredients = async () => {
  if (selectedIngredients.value.length === 0) {
    ElMessage.warning('请先选择或输入食材')
    return
  }

  generating.value = true

  try {
    const response = await fetch('/api/dishes/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ingredients: selectedIngredients.value,
        category: selectedCategory.value || 'main',
        requirements: '适合老年人，软烂易消化'
      })
    })

    const data = await response.json()

    if (data.success && data.data?.generated_dishes) {
      // 多个菜品建议
      generatedDishes.value = data.data.generated_dishes
      ElMessage.success(`生成了 ${generatedDishes.value.length} 道菜品建议`)
    } else if (data.success && data.data?.generated_dish) {
      // 兼容旧版本单个菜品
      generatedDish.value = data.data.generated_dish
      showGenerateDialog.value = true
    } else {
      ElMessage.error(data.error || 'AI生成失败')
    }
  } catch (error) {
    ElMessage.error('AI生成失败: ' + error.message)
  } finally {
    generating.value = false
  }
}

// 保存单个菜品
const saveDish = async (dish) => {
  saving.value = true
  
  try {
    const response = await fetch('/api/dishes/save-generated', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(dish)
    })

    const data = await response.json()

    if (data.success) {
      ElMessage.success(`菜品 "${dish.name}" 保存成功！`)
    } else {
      ElMessage.error(data.message || '保存失败')
    }
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  } finally {
    saving.value = false
  }
}

// 编辑菜品
const editDish = (dish) => {
  editingDish.value = { ...dish }
  generatedDish.value = editingDish.value
  showGenerateDialog.value = true
}

// 获取分类标签
const getCategoryLabel = (category) => {
  const categoryMap = {
    'main': '主食类',
    'soup': '汤品类',
    'vegetable': '素菜类',
    'half_meat': '半荤类',
    'meat': '荤菜类',
    'set_meal': '员工餐套餐'
  }
  return categoryMap[category] || '未分类'
}

// 保存生成的菜品
const saveGeneratedDish = async () => {
  if (!generatedDish.value) return

  saving.value = true

  try {
    const response = await fetch('/api/dishes/save-generated', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(generatedDish.value)
    })

    const data = await response.json()

    if (data.success) {
      ElMessage.success('菜品保存成功！')
      showGenerateDialog.value = false
      generatedDish.value = null
    } else {
      ElMessage.error(data.message || '保存失败')
    }
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  } finally {
    saving.value = false
  }
}

// 文本分析（使用AI语义解析）
const analyzeText = async () => {
  if (!userText.value.trim()) {
    ElMessage.warning('请输入需求描述')
    return
  }

  analyzing.value = true

  try {
    const response = await fetch('/api/dishes/analyze-text', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: userText.value,
        max_suggestions: 10
      })
    })

    const data = await response.json()

    if (data.success) {
      // 保存AI分析结果
      textAiAnalysis.value = data.data.ai_analysis || ''
      healthNotes.value = data.data.health_notes || ''
      needAiSuggestion.value = data.data.need_ai_suggestion || false
      
      textSuggestions.value = data.data.suggestions || []
      
      // 清空之前根据文本生成的菜品
      textGeneratedDishes.value = []
      
      if (textSuggestions.value.length === 0) {
        needAiSuggestion.value = true
        ElMessage.info('未找到匹配的菜品，可以尝试AI生成')
      } else {
        ElMessage.success(`找到 ${textSuggestions.value.length} 道推荐菜品`)
      }
    } else {
      ElMessage.error(data.message || '分析失败')
    }
  } catch (error) {
    ElMessage.error('分析失败: ' + error.message)
  } finally {
    analyzing.value = false
  }
}

// 根据文本需求生成新菜品
const generateFromText = async () => {
  if (!userText.value.trim()) {
    ElMessage.warning('请先输入需求描述')
    return
  }

  generatingFromText.value = true

  try {
    const response = await fetch('/api/dishes/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ingredients: [],  // 不指定具体食材
        category: 'main',
        requirements: userText.value  // 使用用户的需求描述
      })
    })

    const data = await response.json()

    if (data.success && data.data?.generated_dishes) {
      textGeneratedDishes.value = data.data.generated_dishes
      needAiSuggestion.value = false
      ElMessage.success(`根据需求生成了 ${textGeneratedDishes.value.length} 道菜品`)
    } else if (data.success && data.data?.generated_dish) {
      textGeneratedDishes.value = [data.data.generated_dish]
      needAiSuggestion.value = false
    } else {
      ElMessage.error(data.error || 'AI生成失败')
    }
  } catch (error) {
    ElMessage.error('AI生成失败: ' + error.message)
  } finally {
    generatingFromText.value = false
  }
}

// 标签相关辅助函数
const getTagClass = (tags) => {
  if (!tags || tags.length === 0) return ''
  if (tags.includes('recommended')) return 'tag-recommended'
  if (tags.includes('moderate')) return 'tag-moderate'
  if (tags.includes('limited')) return 'tag-limited'
  return 'tag-not-recommended'
}

const getTagType = (tags) => {
  if (!tags || tags.length === 0) return 'info'
  if (tags.includes('recommended')) return 'success'
  if (tags.includes('moderate')) return 'warning'
  if (tags.includes('limited')) return 'danger'
  return 'info'
}

const getTagLabel = (tags) => {
  if (!tags || tags.length === 0) return '未知'
  const labelMap = {
    'recommended': '推荐',
    'moderate': '适量',
    'limited': '限制',
    'not_recommended': '不建议'
  }
  return labelMap[tags[0]] || '未知'
}
</script>

<style scoped>
.dish-suggest {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h1 {
  margin: 0;
  font-size: 28px;
  color: #303133;
}

.subtitle {
  color: #909399;
  margin: 8px 0 0;
}

.suggest-tabs {
  background: #fff;
  border-radius: 8px;
}

.tab-content {
  padding: 20px 0;
}

.input-card {
  max-width: 800px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.results-section {
  margin-top: 24px;
}

.results-section h3 {
  margin-bottom: 16px;
  color: #303133;
}

.results-section .count {
  color: #909399;
  font-size: 14px;
  font-weight: normal;
}

.dish-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
}

.dish-card {
  transition: all 0.3s;
}

.dish-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.dish-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.dish-name {
  font-weight: bold;
  font-size: 16px;
}

.dish-category {
  color: #909399;
  font-size: 13px;
  margin: 8px 0;
}

.dish-description {
  color: #606266;
  font-size: 14px;
  line-height: 1.5;
  margin: 8px 0;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.match-score,
.relevance-score {
  margin-top: 12px;
}

.relevance-score span {
  color: #909399;
  font-size: 13px;
}

/* 标签样式 */
.tag-recommended {
  border-left: 4px solid #67c23a;
}

.tag-moderate {
  border-left: 4px solid #e6a23c;
}

.tag-limited {
  border-left: 4px solid #f56c6c;
}

.tag-not-recommended {
  border-left: 4px solid #909399;
}

/* AI生成弹窗 */
.generated-dish {
  padding: 10px 0;
}

/* AI解析结果显示 */
.analysis-result {
  margin: 20px 0;
  padding: 16px;
  background: #f0f9eb;
  border-radius: 8px;
  border: 1px solid #e1f3d8;
}

.analysis-result h4 {
  margin: 0 0 12px 0;
  color: #67c23a;
  font-size: 14px;
}

.analysis-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.analysis-tag {
  font-size: 13px;
}

/* AI生成的菜品卡片 */
.generated-dish-card {
  border: 2px solid #e6a23c;
  background: #fdf6ec;
}

.dish-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}

/* AI分析结果样式 */
.ai-analysis-result {
  margin: 20px 0;
  padding: 16px;
  background: #ecf5ff;
  border-radius: 8px;
  border: 1px solid #d9ecff;
}

.ai-analysis-result h4 {
  margin: 0 0 12px 0;
  color: #409eff;
  font-size: 14px;
}

.analysis-text {
  color: #303133;
  font-size: 14px;
  line-height: 1.6;
  margin: 8px 0;
}

.health-notes {
  margin-top: 12px;
}

/* AI建议区域 */
.ai-suggestion-section {
  margin-top: 24px;
}
</style>
