<template>
  <div class="health-data">
    <div class="page-header">
      <h1>🏥 老人健康数据管理</h1>
      <p class="subtitle">查看和编辑养老院老人的健康统计数据</p>
    </div>

    <el-tabs v-model="activeTab" class="health-tabs">
      <!-- 基本统计 Tab -->
      <el-tab-pane label="📊 基本统计" name="metadata">
        <el-card class="info-card">
          <template #header>
            <div class="card-header">
              <span>基本信息</span>
              <el-button 
                v-if="!editingMetadata" 
                type="primary" 
                size="small"
                @click="startEditMetadata"
              >
                ✏️ 编辑
              </el-button>
              <div v-else>
                <el-button size="small" @click="cancelEditMetadata">取消</el-button>
                <el-button type="primary" size="small" @click="saveMetadata">保存</el-button>
              </div>
            </div>
          </template>
          
          <el-form v-if="editingMetadata" label-position="top">
            <!-- 基本信息 -->
            <h4 style="margin-bottom: 16px; color: #409eff;">📊 基本信息</h4>
            <el-row :gutter="20">
              <el-col :span="8">
                <el-form-item label="总人数">
                  <el-input-number v-model="editableMetadata.total_elderly" :min="1" />
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="平均年龄">
                  <el-input-number v-model="editableMetadata.average_age" :precision="1" :step="0.1" :min="0" :max="150" />
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="年龄范围">
                  <el-input v-model="editableMetadata.age_range" placeholder="例如: 60-100" />
                </el-form-item>
              </el-col>
            </el-row>

            <el-divider />

            <!-- 性别分布 -->
            <h4 style="margin-bottom: 16px; color: #409eff;">👥 性别分布</h4>
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="女性人数">
                  <el-input-number v-model="editableMetadata.gender_distribution.female.count" :min="0" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="女性占比(%)">
                  <el-input-number v-model="editableMetadata.gender_distribution.female.percentage" :precision="1" :step="0.1" :min="0" :max="100" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="男性人数">
                  <el-input-number v-model="editableMetadata.gender_distribution.male.count" :min="0" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="男性占比(%)">
                  <el-input-number v-model="editableMetadata.gender_distribution.male.percentage" :precision="1" :step="0.1" :min="0" :max="100" />
                </el-form-item>
              </el-col>
            </el-row>

            <el-divider />

            <!-- 年龄分布 -->
            <h4 style="margin-bottom: 16px; color: #409eff;">📈 年龄分布</h4>
            <div v-for="(item, index) in editableAgeDistribution" :key="index" class="age-edit-row">
              <el-row :gutter="10" align="middle">
                <el-col :span="8">
                  <el-form-item :label="index === 0 ? '年龄段' : ''">
                    <el-input v-model="item.range" placeholder="例如: 60-69岁" />
                  </el-form-item>
                </el-col>
                <el-col :span="6">
                  <el-form-item :label="index === 0 ? '人数' : ''">
                    <el-input-number v-model="item.count" :min="0" style="width: 100%" />
                  </el-form-item>
                </el-col>
                <el-col :span="6">
                  <el-form-item :label="index === 0 ? '占比(%)' : ''">
                    <el-input-number v-model="item.percentage" :precision="1" :step="0.1" :min="0" :max="100" style="width: 100%" />
                  </el-form-item>
                </el-col>
                <el-col :span="4">
                  <el-form-item :label="index === 0 ? '操作' : ''">
                    <el-button type="danger" size="small" @click="removeAgeGroup(index)">删除</el-button>
                  </el-form-item>
                </el-col>
              </el-row>
            </div>
            <el-button type="primary" size="small" @click="addAgeGroup" style="margin-top: 10px;">
              ➕ 添加年龄段
            </el-button>
          </el-form>

          <div v-else class="stats-grid">
            <div class="stat-item">
              <div class="stat-value">{{ healthData.metadata?.total_elderly || 0 }}</div>
              <div class="stat-label">总人数</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ healthData.metadata?.average_age || 0 }}岁</div>
              <div class="stat-label">平均年龄</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ healthData.metadata?.age_range || '-' }}</div>
              <div class="stat-label">年龄范围</div>
            </div>
          </div>

          <!-- 性别分布 -->
          <div class="sub-section" v-if="healthData.metadata?.gender_distribution">
            <h4>性别分布</h4>
            <el-row :gutter="20">
              <el-col :span="12">
                <el-progress 
                  type="dashboard" 
                  :percentage="healthData.metadata.gender_distribution.female.percentage"
                  :width="120"
                  color="#e6a23c"
                >
                  <template #default="{ percentage }">
                    <div>
                      <div class="gender-label">👩 女</div>
                      <div class="gender-count">{{ healthData.metadata.gender_distribution.female.count }}人</div>
                    </div>
                  </template>
                </el-progress>
              </el-col>
              <el-col :span="12">
                <el-progress 
                  type="dashboard" 
                  :percentage="healthData.metadata.gender_distribution.male.percentage"
                  :width="120"
                  color="#409eff"
                >
                  <template #default="{ percentage }">
                    <div>
                      <div class="gender-label">👨 男</div>
                      <div class="gender-count">{{ healthData.metadata.gender_distribution.male.count }}人</div>
                    </div>
                  </template>
                </el-progress>
              </el-col>
            </el-row>
          </div>

          <!-- 年龄分布 -->
          <div class="sub-section" v-if="healthData.age_distribution?.length > 0">
            <h4>年龄分布</h4>
            <div class="age-distribution">
              <div 
                v-for="(item, index) in healthData.age_distribution" 
                :key="index"
                class="age-bar"
              >
                <span class="age-range">{{ item.range }}</span>
                <el-progress 
                  :percentage="item.percentage" 
                  :stroke-width="20"
                  :color="getAgeColor(index)"
                />
                <span class="age-count">{{ item.count }}人</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-tab-pane>

      <!-- 慢性病管理 Tab -->
      <el-tab-pane label="🏥 慢性病管理" name="diseases">
        <el-card class="info-card">
          <template #header>
            <div class="card-header">
              <span>慢性病列表</span>
              <el-button type="success" size="small" @click="showAddDiseaseDialog">
                ➕ 添加慢性病
              </el-button>
            </div>
          </template>

          <el-table :data="healthData.chronic_diseases" stripe style="width: 100%">
            <el-table-column prop="name" label="疾病名称" width="180" />
            <el-table-column prop="name_en" label="英文名" width="150" />
            <el-table-column label="患病人数" width="100">
              <template #default="{ row }">
                <el-tag type="danger" size="small">{{ row.count }}人</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="占比" width="120">
              <template #default="{ row }">
                <el-progress :percentage="row.percentage" :stroke-width="10" />
              </template>
            </el-table-column>
            <el-table-column label="风险等级" width="100">
              <template #default="{ row }">
                <el-tag :type="getRiskType(row.risk_level)" size="small">
                  {{ getRiskLabel(row.risk_level) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="饮食要求">
              <template #default="{ row }">
                <el-tag 
                  v-for="(req, idx) in row.dietary_requirements.slice(0, 3)" 
                  :key="idx"
                  type="info"
                  size="small"
                  class="diet-tag"
                >
                  {{ req }}
                </el-tag>
                <span v-if="row.dietary_requirements.length > 3" class="more-tags">
                  +{{ row.dietary_requirements.length - 3 }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150">
              <template #default="{ row, $index }">
                <el-button size="small" @click="editDisease(row, $index)">编辑</el-button>
                <el-button 
                  size="small" 
                  type="danger" 
                  @click="deleteDisease(row.name)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- 膳食指南 Tab -->
      <el-tab-pane label="🍽️ 膳食指南" name="guidelines">
        <el-card class="info-card">
          <template #header>
            <div class="card-header">
              <span>膳食指南设置</span>
              <el-button 
                v-if="!editingGuidelines" 
                type="primary" 
                size="small"
                @click="startEditGuidelines"
              >
                ✏️ 编辑
              </el-button>
              <div v-else>
                <el-button size="small" @click="cancelEditGuidelines">取消</el-button>
                <el-button type="primary" size="small" @click="saveGuidelines">保存</el-button>
              </div>
            </div>
          </template>

          <el-form v-if="editingGuidelines" label-position="top">
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="每日钠盐限制">
                  <el-input v-model="editableGuidelines.daily_sodium_limit" placeholder="例如: 5g" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="每日糖分限制">
                  <el-input v-model="editableGuidelines.daily_sugar_limit" placeholder="例如: 25g" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="膳食纤维目标">
                  <el-input v-model="editableGuidelines.daily_fiber_target" placeholder="例如: 25-30g" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="钙摄入目标">
                  <el-input v-model="editableGuidelines.calcium_target" placeholder="例如: 800mg/天" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="蛋白质目标">
                  <el-input v-model="editableGuidelines.protein_target" placeholder="例如: 60-80g/天" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="Omega-3目标">
                  <el-input v-model="editableGuidelines.omega3_target" placeholder="例如: 250mg/天" />
                </el-form-item>
              </el-col>
            </el-row>

            <el-form-item label="推荐烹饪方式">
              <el-select v-model="editableGuidelines.cooking_methods_priority" multiple placeholder="选择推荐方式" style="width: 100%">
                <el-option label="蒸" value="蒸" />
                <el-option label="煮" value="煮" />
                <el-option label="炖" value="炖" />
                <el-option label="白灼" value="白灼" />
                <el-option label="清炒" value="清炒" />
                <el-option label="红烧" value="红烧" />
                <el-option label="煎" value="煎" />
                <el-option label="烤" value="烤" />
              </el-select>
            </el-form-item>

            <el-form-item label="限制烹饪方式">
              <el-select v-model="editableGuidelines.cooking_methods_limit" multiple placeholder="选择限制方式" style="width: 100%">
                <el-option label="油炸" value="油炸" />
                <el-option label="红烧（限量）" value="红烧（限量）" />
                <el-option label="腌制（禁用）" value="腌制（禁用）" />
                <el-option label="辛辣" value="辛辣" />
              </el-select>
            </el-form-item>
          </el-form>

          <div v-else class="guidelines-display">
            <el-row :gutter="20">
              <el-col :span="8" v-for="(value, key) in displayGuidelines" :key="key">
                <div class="guideline-item">
                  <div class="guideline-value">{{ value }}</div>
                  <div class="guideline-label">{{ getGuidelineLabel(key) }}</div>
                </div>
              </el-col>
            </el-row>

            <div class="cooking-methods" v-if="healthData.dietary_guidelines?.cooking_methods_priority">
              <h4>推荐烹饪方式</h4>
              <div class="method-tags">
                <el-tag 
                  v-for="method in healthData.dietary_guidelines.cooking_methods_priority" 
                  :key="method"
                  type="success"
                  size="large"
                >
                  {{ method }}
                </el-tag>
              </div>
            </div>

            <div class="cooking-methods" v-if="healthData.dietary_guidelines?.cooking_methods_limit">
              <h4>限制烹饪方式</h4>
              <div class="method-tags">
                <el-tag 
                  v-for="method in healthData.dietary_guidelines.cooking_methods_limit" 
                  :key="method"
                  type="danger"
                  size="large"
                >
                  {{ method }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>
      </el-tab-pane>

      <!-- 营养挑战 Tab -->
      <el-tab-pane label="⚠️ 营养挑战" name="challenges">
        <el-card class="info-card">
          <template #header>
            <span>关键营养挑战</span>
          </template>

          <el-table :data="healthData.key_nutrition_challenges" stripe style="width: 100%">
            <el-table-column prop="challenge" label="挑战" width="200" />
            <el-table-column prop="affected_population" label="受影响人群" width="200" />
            <el-table-column prop="requirement" label="饮食要求" />
            <el-table-column label="优先级" width="100">
              <template #default="{ row }">
                <el-tag :type="getPriorityType(row.priority)" size="small">
                  {{ row.priority }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-tab-pane>

      <!-- 智能解析 Tab (已禁用) -->
      <!--
      <el-tab-pane label="🤖 智能解析" name="smart-parse">
        ... 智能解析功能代码保留但隐藏 ...
      </el-tab-pane>
      -->
    </el-tabs>

    <!-- 添加/编辑慢性病对话框 -->
    <el-dialog
      v-model="showDiseaseDialog"
      :title="editingDiseaseIndex >= 0 ? '编辑慢性病' : '添加慢性病'"
      width="600px"
    >
      <el-form :model="currentDisease" label-position="top">
        <el-form-item label="疾病名称" required>
          <el-input v-model="currentDisease.name" placeholder="例如: 高血压" />
        </el-form-item>
        <el-form-item label="英文名称">
          <el-input v-model="currentDisease.name_en" placeholder="例如: Hypertension" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="患病人数" required>
              <el-input-number v-model="currentDisease.count" :min="0" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="占比(%)" required>
              <el-input-number v-model="currentDisease.percentage" :min="0" :max="100" :precision="1" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="风险等级" required>
          <el-select v-model="currentDisease.risk_level" style="width: 100%">
            <el-option label="高风险" value="high" />
            <el-option label="中风险" value="medium" />
            <el-option label="低风险" value="low" />
          </el-select>
        </el-form-item>
        <el-form-item label="饮食要求">
          <el-select
            v-model="currentDisease.dietary_requirements"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="选择或输入饮食要求"
            style="width: 100%"
          >
            <el-option label="低钠" value="低钠" />
            <el-option label="低脂" value="低脂" />
            <el-option label="低糖" value="低糖" />
            <el-option label="低GI" value="低GI" />
            <el-option label="控糖" value="控糖" />
            <el-option label="高钙" value="高钙" />
            <el-option label="软食" value="软食" />
            <el-option label="易消化" value="易消化" />
            <el-option label="高蛋白" value="高蛋白" />
            <el-option label="限蛋白" value="限蛋白" />
          </el-select>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showDiseaseDialog = false">取消</el-button>
        <el-button type="primary" @click="saveDisease">
          {{ editingDiseaseIndex >= 0 ? '保存修改' : '添加' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'

const activeTab = ref('metadata')
const healthData = ref({})
const loading = ref(false)

// 编辑状态
const editingMetadata = ref(false)
const editableMetadata = ref({})
const editableAgeDistribution = ref([])
const editingGuidelines = ref(false)
const editableGuidelines = ref({})

// 慢性病编辑
const showDiseaseDialog = ref(false)
const editingDiseaseIndex = ref(-1)
const currentDisease = ref({
  name: '',
  name_en: '',
  count: 0,
  percentage: 0,
  risk_level: 'medium',
  dietary_requirements: []
})

// 智能解析
const parseText = ref('')
const parseResult = ref(null)
const parsing = ref(false)
const updating = ref(false)

// 获取健康数据
const fetchHealthData = async () => {
  loading.value = true
  try {
    const response = await fetch('/api/health-data/')
    const data = await response.json()
    if (data.success) {
      healthData.value = data.data
    }
  } catch (error) {
    ElMessage.error('获取健康数据失败: ' + error.message)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchHealthData()
})

// 元数据编辑
const startEditMetadata = () => {
  // 初始化基本信息
  editableMetadata.value = {
    ...healthData.value.metadata,
    total_elderly: healthData.value.metadata?.total_elderly || 0,
    average_age: healthData.value.metadata?.average_age || 0,
    age_range: healthData.value.metadata?.age_range || '',
    // 初始化性别分布
    gender_distribution: {
      female: {
        count: healthData.value.metadata?.gender_distribution?.female?.count || 0,
        percentage: healthData.value.metadata?.gender_distribution?.female?.percentage || 0
      },
      male: {
        count: healthData.value.metadata?.gender_distribution?.male?.count || 0,
        percentage: healthData.value.metadata?.gender_distribution?.male?.percentage || 0
      }
    }
  }
  // 初始化年龄分布（深拷贝）
  editableAgeDistribution.value = JSON.parse(JSON.stringify(healthData.value.age_distribution || []))
  editingMetadata.value = true
}

const cancelEditMetadata = () => {
  editingMetadata.value = false
  editableAgeDistribution.value = []
}

const addAgeGroup = () => {
  editableAgeDistribution.value.push({
    range: '',
    count: 0,
    percentage: 0
  })
}

const removeAgeGroup = (index) => {
  editableAgeDistribution.value.splice(index, 1)
}

const saveMetadata = async () => {
  try {
    const response = await fetch('/api/health-data/', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        metadata: editableMetadata.value,
        age_distribution: editableAgeDistribution.value
      })
    })
    const data = await response.json()
    if (data.success) {
      healthData.value.metadata = { ...healthData.value.metadata, ...editableMetadata.value }
      healthData.value.age_distribution = [...editableAgeDistribution.value]
      ElMessage.success('基本统计更新成功')
      editingMetadata.value = false
      editableAgeDistribution.value = []
    } else {
      ElMessage.error(data.message || '保存失败')
    }
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  }
}

// 膳食指南编辑
const startEditGuidelines = () => {
  editableGuidelines.value = { 
    ...healthData.value.dietary_guidelines,
    cooking_methods_priority: healthData.value.dietary_guidelines?.cooking_methods_priority || [],
    cooking_methods_limit: healthData.value.dietary_guidelines?.cooking_methods_limit || []
  }
  editingGuidelines.value = true
}

const cancelEditGuidelines = () => {
  editingGuidelines.value = false
}

const saveGuidelines = async () => {
  try {
    const response = await fetch('/api/health-data/', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dietary_guidelines: editableGuidelines.value })
    })
    const data = await response.json()
    if (data.success) {
      healthData.value.dietary_guidelines = { ...healthData.value.dietary_guidelines, ...editableGuidelines.value }
      ElMessage.success('膳食指南更新成功')
      editingGuidelines.value = false
    } else {
      ElMessage.error(data.message || '保存失败')
    }
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  }
}

// 慢性病管理
const showAddDiseaseDialog = () => {
  editingDiseaseIndex.value = -1
  currentDisease.value = {
    name: '',
    name_en: '',
    count: 0,
    percentage: 0,
    risk_level: 'medium',
    dietary_requirements: []
  }
  showDiseaseDialog.value = true
}

const editDisease = (disease, index) => {
  editingDiseaseIndex.value = index
  currentDisease.value = { ...disease }
  showDiseaseDialog.value = true
}

const saveDisease = async () => {
  if (!currentDisease.value.name) {
    ElMessage.warning('请输入疾病名称')
    return
  }

  try {
    if (editingDiseaseIndex.value >= 0) {
      healthData.value.chronic_diseases[editingDiseaseIndex.value] = { ...currentDisease.value }
    } else {
      healthData.value.chronic_diseases.push({ ...currentDisease.value })
    }

    healthData.value.chronic_diseases.sort((a, b) => b.count - a.count)

    const response = await fetch('/api/health-data/', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ chronic_diseases: healthData.value.chronic_diseases })
    })
    
    const data = await response.json()
    if (data.success) {
      ElMessage.success(editingDiseaseIndex.value >= 0 ? '慢性病更新成功' : '慢性病添加成功')
      showDiseaseDialog.value = false
    } else {
      ElMessage.error(data.message || '保存失败')
    }
  } catch (error) {
    ElMessage.error('保存失败: ' + error.message)
  }
}

const deleteDisease = async (diseaseName) => {
  try {
    await import('element-plus').then(({ ElMessageBox }) => 
      ElMessageBox.confirm(
        `确定要删除慢性病"${diseaseName}"吗？`,
        '确认删除',
        { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
      )
    )

    const response = await fetch(`/api/health-data/diseases/${encodeURIComponent(diseaseName)}`, {
      method: 'DELETE'
    })
    const data = await response.json()
    
    if (data.success) {
      healthData.value.chronic_diseases = healthData.value.chronic_diseases.filter(
        d => d.name !== diseaseName
      )
      ElMessage.success('删除成功')
    } else {
      ElMessage.error(data.message || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败: ' + error.message)
    }
  }
}

// 智能解析功能
const loadTemplate = async () => {
  try {
    const response = await fetch('/api/health-data/smart-parse/template')
    const data = await response.json()
    if (data.success) {
      parseText.value = data.data.template
      ElMessage.success('已加载示例文本')
    }
  } catch (error) {
    ElMessage.error('加载示例失败: ' + error.message)
  }
}

const parseHealthData = async () => {
  if (!parseText.value.trim()) {
    ElMessage.warning('请输入要解析的文本')
    return
  }

  parsing.value = true
  parseResult.value = null

  try {
    const response = await fetch('/api/health-data/smart-parse', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: parseText.value })
    })
    
    const data = await response.json()
    if (data.success) {
      parseResult.value = data
      if (data.data.parsed) {
        ElMessage.success(data.message || '解析完成')
      }
    } else {
      ElMessage.error(data.message || '解析失败')
    }
  } catch (error) {
    ElMessage.error('解析失败: ' + error.message)
  } finally {
    parsing.value = false
  }
}

const confirmUpdate = async () => {
  if (!parseResult.value?.data?.parsed) {
    ElMessage.warning('没有可更新的数据')
    return
  }

  updating.value = true

  try {
    const response = await fetch('/api/health-data/smart-parse/confirm', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ parsed_data: parseResult.value.data.parsed })
    })
    
    const data = await response.json()
    if (data.success) {
      ElMessage.success('健康数据更新成功')
      healthData.value = data.data.updated_data
      parseResult.value = null
      parseText.value = ''
    } else {
      ElMessage.error(data.message || '更新失败')
    }
  } catch (error) {
    ElMessage.error('更新失败: ' + error.message)
  } finally {
    updating.value = false
  }
}

// 辅助函数
const displayGuidelines = computed(() => {
  const guidelines = healthData.value.dietary_guidelines || {}
  return {
    daily_sodium_limit: guidelines.daily_sodium_limit || '-',
    daily_sugar_limit: guidelines.daily_sugar_limit || '-',
    daily_fiber_target: guidelines.daily_fiber_target || '-',
    calcium_target: guidelines.calcium_target || '-',
    protein_target: guidelines.protein_target || '-',
    omega3_target: guidelines.omega3_target || '-'
  }
})

const getGuidelineLabel = (key) => {
  const labels = {
    daily_sodium_limit: '每日钠盐限制',
    daily_sugar_limit: '每日糖分限制',
    daily_fiber_target: '膳食纤维目标',
    calcium_target: '钙摄入目标',
    protein_target: '蛋白质目标',
    omega3_target: 'Omega-3目标'
  }
  return labels[key] || key
}

const getRiskType = (level) => {
  const types = { 'high': 'danger', 'medium': 'warning', 'low': 'info' }
  return types[level] || 'info'
}

const getRiskLabel = (level) => {
  const labels = { 'high': '高风险', 'medium': '中风险', 'low': '低风险' }
  return labels[level] || level
}

const getPriorityType = (priority) => {
  if (priority === '最高') return 'danger'
  if (priority === '高') return 'warning'
  if (priority === '中') return 'info'
  return 'success'
}

const getAgeColor = (index) => {
  const colors = ['#67c23a', '#409eff', '#e6a23c', '#f56c6c', '#909399', '#b37feb']
  return colors[index % colors.length]
}

const isExistingDisease = (diseaseName) => {
  const existingNames = healthData.value.chronic_diseases?.map(d => d.name) || []
  return existingNames.includes(diseaseName)
}

const formatMetadataChanges = (metadata) => {
  const original = healthData.value.metadata || {}
  const changes = []
  
  if (metadata.total_elderly !== undefined) {
    changes.push({
      field: '总人数',
      newValue: `${metadata.total_elderly}人`,
      originalValue: `${original.total_elderly || '未知'}人`
    })
  }
  
  if (metadata.average_age !== undefined) {
    changes.push({
      field: '平均年龄',
      newValue: `${metadata.average_age}岁`,
      originalValue: `${original.average_age || '未知'}岁`
    })
  }
  
  if (metadata.age_range) {
    changes.push({
      field: '年龄范围',
      newValue: metadata.age_range,
      originalValue: original.age_range || '-'
    })
  }
  
  return changes
}
</script>

<style scoped>
.health-data {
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

.health-tabs {
  background: #fff;
  border-radius: 8px;
}

.info-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stats-grid {
  display: flex;
  justify-content: space-around;
  padding: 20px 0;
}

.stat-item {
  text-align: center;
}

.stat-value {
  font-size: 36px;
  font-weight: bold;
  color: #409eff;
}

.stat-label {
  color: #909399;
  margin-top: 8px;
}

.sub-section {
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;
}

.sub-section h4 {
  margin-bottom: 16px;
  color: #606266;
}

.gender-label {
  font-size: 16px;
}

.gender-count {
  font-size: 14px;
  color: #909399;
}

.age-distribution {
  padding: 0 20px;
}

.age-bar {
  display: flex;
  align-items: center;
  margin-bottom: 12px;
}

.age-range {
  width: 100px;
  color: #606266;
}

.age-bar .el-progress {
  flex: 1;
  margin: 0 15px;
}

.age-count {
  width: 60px;
  text-align: right;
  color: #909399;
}

.diet-tag {
  margin-right: 6px;
  margin-bottom: 4px;
}

.more-tags {
  color: #909399;
  font-size: 12px;
}

.guidelines-display {
  padding: 20px;
}

.guideline-item {
  text-align: center;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 20px;
}

.guideline-value {
  font-size: 24px;
  font-weight: bold;
  color: #409eff;
}

.guideline-label {
  color: #909399;
  margin-top: 8px;
  font-size: 14px;
}

.cooking-methods {
  margin-top: 30px;
}

.cooking-methods h4 {
  margin-bottom: 16px;
  color: #606266;
}

.method-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

/* 智能解析样式 */
.smart-parse-section {
  padding: 0 20px;
}

.description {
  color: #606266;
  margin-bottom: 16px;
  line-height: 1.6;
}

.parse-actions {
  margin-top: 16px;
  display: flex;
  gap: 12px;
}

.parse-result {
  margin-top: 24px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
}

.result-section {
  margin-bottom: 20px;
}

.result-section h4 {
  margin-bottom: 12px;
  color: #303133;
}

.confirm-actions {
  margin-top: 24px;
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

/* 年龄分布编辑样式 */
.age-edit-row {
  margin-bottom: 8px;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
}

.age-edit-row:hover {
  background: #ebeef5;
}
</style>
