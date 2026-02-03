<template>
  <div class="prompt-templates-page">
    <h1>提示词模板管理</h1>
    <p class="desc">创建和管理用于菜谱分析的提示词模板</p>

    <!-- 操作栏 -->
    <div class="action-bar">
      <el-tabs v-model="activeCategory" class="category-tabs">
        <el-tab-pane label="全部" name="all"></el-tab-pane>
        <el-tab-pane label="综合分析" name="comprehensive"></el-tab-pane>
        <el-tab-pane label="专项分析" name="specialized"></el-tab-pane>
        <el-tab-pane label="快速评估" name="quick"></el-tab-pane>
        <el-tab-pane label="自定义" name="custom"></el-tab-pane>
      </el-tabs>
      <el-button type="primary" @click="createTemplate">
        <el-icon><Plus /></el-icon> 新建提示词模板
      </el-button>
    </div>

    <!-- 模板列表 -->
    <div class="templates-grid">
      <div 
        v-for="template in filteredTemplates" 
        :key="template.id"
        class="template-card"
        :class="{ 'is-default': template.is_default, 'is-custom': template.is_custom }"
      >
        <div class="template-header">
          <div class="template-name">
            <el-icon v-if="template.is_default"><StarFilled /></el-icon>
            <span>{{ template.name }}</span>
          </div>
          <el-tag size="small" :type="getCategoryType(template.category)">
            {{ getCategoryName(template.category) }}
          </el-tag>
        </div>
        
        <div class="template-description">{{ template.description }}</div>
        
        <div class="template-meta">
          <span v-if="template.is_custom" class="custom-badge">自定义</span>
          <span v-else class="system-badge">系统内置</span>
        </div>

        <div class="template-actions">
          <el-button-group>
            <el-button size="small" @click="previewTemplate(template)">
              <el-icon><View /></el-icon> 预览
            </el-button>
            <el-button
              size="small"
              @click="editTemplate(template)"
            >
              <el-icon><Edit /></el-icon> 编辑
            </el-button>
            <el-button 
              size="small" 
              @click="duplicateTemplate(template)"
            >
              <el-icon><CopyDocument /></el-icon> 复制
            </el-button>
            <el-button 
              size="small" 
              type="danger" 
              @click="deleteTemplate(template)"
              :disabled="!template.is_custom"
            >
              <el-icon><Delete /></el-icon>
            </el-button>
          </el-button-group>
          
          <el-button 
            v-if="!template.is_default"
            size="small" 
            type="warning" 
            plain
            @click="setAsDefault(template)"
          >
            设为默认
          </el-button>
          <el-tag v-else type="warning" size="small">默认模板</el-tag>
        </div>
      </div>
    </div>

    <!-- 新建/编辑模板对话框 -->
    <el-dialog
      v-model="showEditDialog"
      :title="isEditing ? '编辑提示词模板' : '新建提示词模板'"
      width="800px"
      :close-on-click-modal="false"
    >
      <el-form :model="editForm" label-width="100px">
        <el-form-item label="模板名称" required>
          <el-input v-model="editForm.name" placeholder="输入模板名称" />
        </el-form-item>
        
        <el-form-item label="模板描述">
          <el-input 
            v-model="editForm.description" 
            type="textarea" 
            :rows="2"
            placeholder="描述这个模板的用途" 
          />
        </el-form-item>
        
        <el-form-item label="分类">
          <el-select v-model="editForm.category" placeholder="选择分类">
            <el-option label="综合分析" value="comprehensive" />
            <el-option label="专项分析" value="specialized" />
            <el-option label="快速评估" value="quick" />
            <el-option label="自定义" value="custom" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="提示词内容" required>
          <el-input
            v-model="editForm.system_prompt"
            type="textarea"
            :rows="20"
            placeholder="输入完整的提示词内容。可使用占位符：{menu_content} - 菜谱内容, {elderly_count} - 老人总数, {ingredients_count} - 食材种类, {challenges} - 营养挑战"
          />
          <div class="form-tip">
            提示：此提示词将直接发送给AI大模型。使用 {menu_content} 占位符在需要插入菜谱内容的位置。
          </div>
        </el-form-item>
        
        <el-form-item label="其他参数">
          <el-input
            v-model="parametersJson"
            type="textarea"
            :rows="3"
            placeholder='{"focus_risks": ["高钠", "高脂"], "output_format": "full_report"}'
          />
        </el-form-item>
        
        <el-form-item label="设为默认">
          <el-switch v-model="editForm.is_default" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" @click="saveTemplate" :loading="isSaving">
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 预览对话框 -->
    <el-dialog
      v-model="showPreviewDialog"
      title="提示词预览"
      width="700px"
    >
      <el-input
        type="textarea"
        :rows="20"
        :value="previewData.system_prompt"
        readonly
        class="preview-textarea"
      />
      <div style="margin-top: 12px; text-align: right;">
        <el-button
          type="primary"
          text
          @click="copyToClipboard(previewData.system_prompt)"
        >
          复制到剪贴板
        </el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'

const activeCategory = ref('all')
const templates = ref([])
const showEditDialog = ref(false)
const isEditing = ref(false)
const editForm = ref({
  name: '',
  description: '',
  category: 'custom',
  system_prompt: '',
  parameters: {},
  is_default: false
})
const parametersJson = ref('{}')
const isSaving = ref(false)

const showPreviewDialog = ref(false)
const previewData = ref({
  system_prompt: ''
})

// 过滤模板
const filteredTemplates = computed(() => {
  if (activeCategory.value === 'all') {
    return templates.value
  }
  return templates.value.filter(t => t.category === activeCategory.value)
})

// 获取分类显示名称
const getCategoryName = (category) => {
  const names = {
    'comprehensive': '综合分析',
    'specialized': '专项分析',
    'quick': '快速评估',
    'custom': '自定义'
  }
  return names[category] || category
}

// 获取分类标签类型
const getCategoryType = (category) => {
  const types = {
    'comprehensive': 'primary',
    'specialized': 'success',
    'quick': 'warning',
    'custom': 'info'
  }
  return types[category] || 'info'
}

// 加载模板列表
const loadTemplates = async () => {
  try {
    const response = await axios.get('/api/settings/prompts')
    if (response.data.success) {
      templates.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('加载模板列表失败')
    console.error(error)
  }
}

// 预览模板
const previewTemplate = async (template) => {
  try {
    // 使用默认的菜谱内容进行预览
    const sampleMenu = `周一：
早餐：白粥、馒头、鸡蛋
午餐：红烧肉、青菜、米饭
晚餐：炒面、豆腐汤

周二：
早餐：豆浆、油条
午餐：鱼香肉丝、西红柿蛋汤、米饭
晚餐：白灼虾、青椒炒肉`
    
    const response = await axios.get(
      `/api/settings/prompts/${template.id}/preview`,
      { params: { menu_content: sampleMenu } }
    )
    
    if (response.data.success) {
      previewData.value = response.data.data
      showPreviewDialog.value = true
    }
  } catch (error) {
    ElMessage.error('预览失败')
    console.error(error)
  }
}

// 编辑模板
const editTemplate = async (template) => {
  isEditing.value = true

  // 如果是系统模板，需要先获取完整的提示词内容
  let systemPrompt = template.system_prompt || ''
  if (!template.is_custom && !systemPrompt) {
    try {
      const sampleMenu = `周一：
早餐：白粥、馒头、鸡蛋
午餐：红烧肉、青菜、米饭
晚餐：炒面、豆腐汤`
      const response = await axios.get(
        `/api/settings/prompts/${template.id}/preview`,
        { params: { menu_content: sampleMenu } }
      )
      if (response.data.success) {
        systemPrompt = response.data.data.system_prompt
      }
    } catch (error) {
      console.error('获取提示词内容失败:', error)
    }
  }

  editForm.value = {
    name: template.name,
    description: template.description,
    category: template.category,
    system_prompt: systemPrompt,
    parameters: template.parameters || {},
    is_default: template.is_default
  }
  parametersJson.value = JSON.stringify(editForm.value.parameters, null, 2)
  showEditDialog.value = true
}

// 新建模板
const createTemplate = () => {
  isEditing.value = false
  editForm.value = {
    name: '',
    description: '',
    category: 'custom',
    system_prompt: '',
    parameters: {},
    is_default: false
  }
  parametersJson.value = '{}'
  showEditDialog.value = true
}

// 复制模板
const duplicateTemplate = async (template) => {
  try {
    const response = await axios.post(`/api/settings/prompts/${template.id}/duplicate`)
    if (response.data.success) {
      ElMessage.success('模板复制成功')
      loadTemplates()
    }
  } catch (error) {
    ElMessage.error('复制失败')
    console.error(error)
  }
}

// 删除模板
const deleteTemplate = async (template) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除模板"${template.name}"吗？此操作不可恢复。`,
      '确认删除',
      { type: 'warning' }
    )
    
    const response = await axios.delete(`/api/settings/prompts/${template.id}`)
    if (response.data.success) {
      ElMessage.success('删除成功')
      loadTemplates()
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
      console.error(error)
    }
  }
}

// 设为默认
const setAsDefault = async (template) => {
  try {
    const response = await axios.post(`/api/settings/prompts/${template.id}/set-default`)
    if (response.data.success) {
      ElMessage.success('已设为默认模板')
      loadTemplates()
    }
  } catch (error) {
    ElMessage.error('设置失败')
    console.error(error)
  }
}

// 保存模板
const saveTemplate = async () => {
  if (!editForm.value.name.trim()) {
    ElMessage.warning('请输入模板名称')
    return
  }
  
  if (!editForm.value.system_prompt.trim()) {
    ElMessage.warning('请输入系统提示词')
    return
  }
  
  try {
    // 解析参数JSON
    try {
      editForm.value.parameters = JSON.parse(parametersJson.value || '{}')
    } catch (e) {
      editForm.value.parameters = {}
    }
    
    isSaving.value = true
    
    if (isEditing.value) {
      // 更新现有模板
      // 需要获取当前编辑的模板ID
      const currentTemplate = templates.value.find(
        t => t.name === editForm.value.name && t.is_custom
      )
      if (currentTemplate) {
        const response = await axios.put(
          `/api/settings/prompts/${currentTemplate.id}`,
          editForm.value
        )
        if (response.data.success) {
          ElMessage.success('更新成功')
        }
      }
    } else {
      // 创建新模板
      const response = await axios.post('/api/settings/prompts', editForm.value)
      if (response.data.success) {
        ElMessage.success('创建成功')
      }
    }
    
    showEditDialog.value = false
    loadTemplates()
  } catch (error) {
    ElMessage.error('保存失败')
    console.error(error)
  } finally {
    isSaving.value = false
  }
}

// 复制到剪贴板
const copyToClipboard = async (text) => {
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败')
  }
}

// 添加新建按钮到页面
onMounted(() => {
  loadTemplates()
})

// 监听编辑对话框打开时，添加新建按钮
watch(showEditDialog, (val) => {
  if (val) {
    // 可以在这里添加一些初始化逻辑
  }
})

// 暴露方法给父组件
defineExpose({
  createTemplate
})
</script>

<style scoped>
.prompt-templates-page {
  max-width: 1200px;
  margin: 0 auto;
}

.prompt-templates-page h1 {
  margin-bottom: 8px;
}

.desc {
  color: #666;
  margin-bottom: 24px;
}

.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.action-bar .category-tabs {
  margin-bottom: 0;
  flex: 1;
}

.action-bar .el-button {
  margin-left: 16px;
}

.templates-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 20px;
}

.template-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.05);
  border: 2px solid transparent;
  transition: all 0.3s;
}

.template-card:hover {
  box-shadow: 0 4px 20px rgba(0,0,0,0.1);
}

.template-card.is-default {
  border-color: #e6a23c;
}

.template-card.is-custom {
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8eb 100%);
}

.template-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.template-name {
  font-size: 16px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
}

.template-description {
  color: #666;
  font-size: 14px;
  margin-bottom: 12px;
  line-height: 1.5;
}

.template-meta {
  margin-bottom: 16px;
}

.custom-badge,
.system-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.custom-badge {
  background: #409eff20;
  color: #409eff;
}

.system-badge {
  background: #90939920;
  color: #909399;
}

.template-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 12px;
  border-top: 1px solid #eee;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.preview-textarea {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
  margin-bottom: 8px;
}
</style>