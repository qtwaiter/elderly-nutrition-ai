<template>
  <div class="upload-page">
    <h1>上传周菜谱</h1>
    <p class="desc">支持 Excel、Word、Markdown、文本文件，或直接粘贴菜谱内容</p>

    <!-- 上传方式切换 -->
    <el-tabs v-model="uploadType" class="upload-tabs">
      <el-tab-pane label="文件上传" name="file">
        <div class="upload-area">
          <el-upload
            class="drag-uploader"
            drag
            action="/api/upload/"
            :on-success="handleUploadSuccess"
            :on-error="handleUploadError"
            :before-upload="beforeUpload"
            accept=".xlsx,.xls,.docx,.md,.txt"
          >
            <el-icon class="el-icon--upload" :size="64" color="#667eea"><upload-filled /></el-icon>
            <div class="el-upload__text">
              拖拽文件到此处或 <em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                支持格式：Excel (.xlsx, .xls)、Word (.docx)、Markdown (.md)、文本 (.txt)
                <br>文件大小不超过 10MB
              </div>
            </template>
          </el-upload>
        </div>
      </el-tab-pane>

      <el-tab-pane label="文本输入" name="text">
        <div class="text-input-area">
          <el-alert
            type="info"
            :closable="false"
            style="margin-bottom: 16px"
          >
            <template #title>
              <strong>智能文本分析</strong> - 直接粘贴菜谱文本，AI会自动理解内容，无需严格格式
            </template>
          </el-alert>
          <el-input
            v-model="menuContent"
            type="textarea"
            :rows="15"
            placeholder="请直接粘贴周菜谱内容，支持任意格式：

示例1（简单列表）：
周一早餐：粥、馒头、鸡蛋
周一午餐：红烧肉、青菜、米饭
...

示例2（自然语言）：
这周菜谱包括：红烧肉、清蒸鱼、炒青菜、米饭等等

示例3（表格形式）：
日期  早餐    午餐    晚餐
周一  粥     红烧肉  面条
...

AI会自动理解并分析其中的营养风险"
          />
          <div class="text-actions">
            <el-button @click="menuContent = ''">清空</el-button>
            <el-button type="primary" @click="submitText">
              下一步：确认内容
            </el-button>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 解析预览和确认 -->
    <div v-if="parsedMenu" class="preview-section">
      <h3>确认菜谱内容</h3>
      <el-alert
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 16px"
      >
        <template #title>
          请检查下方解析出的菜谱内容，如有需要可以直接修改
        </template>
      </el-alert>
      
      <!-- 可编辑的菜谱内容 -->
      <div class="editable-content">
        <el-input
          v-model="editableMenuContent"
          type="textarea"
          :rows="15"
          placeholder="菜谱内容将显示在这里"
          class="content-textarea"
        />
      </div>

      <!-- 提示词模板选择 -->
      <div class="prompt-selector">
        <div class="selector-header">
          <el-icon><EditPen /></el-icon>
          <span>选择分析模板</span>
        </div>
        <el-radio-group v-model="selectedPromptTemplateId" class="template-radio-group">
          <el-radio-button
            v-for="template in promptTemplates"
            :key="template.id"
            :label="template.id"
          >
            {{ template.name }}
            <el-tag v-if="template.is_default" type="warning" size="small" class="default-tag">
              默认
            </el-tag>
          </el-radio-button>
        </el-radio-group>
        <div class="template-desc" v-if="selectedTemplate">
          {{ selectedTemplate.description }}
        </div>
        <div class="template-actions-row">
          <el-button text type="primary" @click="goToPromptManagement">
            <el-icon><Setting /></el-icon>
            管理模板
          </el-button>
        </div>
      </div>

      <div class="preview-actions">
        <el-button @click="resetUpload">重新上传</el-button>
        <el-button type="primary" @click="confirmAndAnalyze" :loading="isAnalyzing" size="large">
          确认无误，开始分析
        </el-button>
      </div>
    </div>

    <!-- 分析进度 -->
    <el-dialog
      v-model="showProgress"
      title="AI分析中"
      width="400px"
      :close-on-click-modal="false"
      :show-close="false"
    >
      <div class="progress-content">
        <el-progress
          :percentage="analysisProgress"
          :status="analysisStatus"
          :stroke-width="12"
        />
        <p class="progress-text">{{ progressText }}</p>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAppStore } from '../stores/app'

const router = useRouter()
const appStore = useAppStore()

const uploadType = ref('file')
const menuContent = ref('')
const isSubmitting = ref(false)
const isAnalyzing = ref(false)
const parsedMenu = ref(null)
const editableMenuContent = ref('')
const filePath = ref('')
const promptTemplates = ref([])
const selectedPromptTemplateId = ref('')

const showProgress = ref(false)
const analysisProgress = ref(0)
const analysisStatus = ref('')
const progressText = ref('正在初始化...')

// 获取选中的模板
const selectedTemplate = computed(() => {
  return promptTemplates.value.find(t => t.id === selectedPromptTemplateId.value)
})

// 加载提示词模板列表
const loadPromptTemplates = async () => {
  try {
    const response = await axios.get('/api/settings/prompts')
    if (response.data.success) {
      promptTemplates.value = response.data.data
      // 设置默认选中的模板
      const defaultTemplate = promptTemplates.value.find(t => t.is_default)
      if (defaultTemplate) {
        selectedPromptTemplateId.value = defaultTemplate.id
      } else if (promptTemplates.value.length > 0) {
        selectedPromptTemplateId.value = promptTemplates.value[0].id
      }
    }
  } catch (error) {
    console.error('加载提示词模板失败:', error)
  }
}

// 跳转到模板管理页面
const goToPromptManagement = () => {
  router.push('/prompts')
}

const beforeUpload = (file) => {
  const allowedTypes = ['.xlsx', '.xls', '.docx', '.md', '.txt']
  const ext = file.name.slice(file.name.lastIndexOf('.')).toLowerCase()

  if (!allowedTypes.includes(ext)) {
    ElMessage.error('不支持的文件类型')
    return false
  }

  if (file.size > 10 * 1024 * 1024) {
    ElMessage.error('文件大小超过10MB限制')
    return false
  }

  return true
}

const handleUploadSuccess = (response) => {
  console.log('上传响应:', JSON.stringify(response, null, 2))
  
  // Element Plus 上传组件返回的响应格式
  let result = response
  let menuData = null
  let filePathValue = ''
  
  if (response && typeof response === 'object') {
    // 情况1: response 是后端返回的数据本身
    if (response.success && response.data) {
      result = response
      menuData = response.data.menu
      filePathValue = response.data.file_path
      console.log('情况1: response.success && response.data')
    }
    // 情况2: response 有嵌套的 data 属性
    else if (response.data && response.data.success && response.data.data) {
      result = response.data
      menuData = response.data.data.menu
      filePathValue = response.data.data.file_path
      console.log('情况2: response.data.success && response.data.data')
    }
    // 情况3: 直接是 data 属性
    else if (response.data) {
      console.log('情况3: 只有 response.data')
      menuData = response.data.menu || response.data
      filePathValue = response.data.file_path || ''
      result = { success: true, data: response.data }
    }
    // 情况4: 没有任何嵌套
    else {
      console.log('情况4: 无嵌套结构')
      result = response
      menuData = response.menu || response
      filePathValue = response.file_path || ''
    }
  }
  
  console.log('解析结果:', { result, menuData, filePathValue })
  
  if (menuData) {
    parsedMenu.value = menuData
    filePath.value = filePathValue
    
    // 提取菜谱内容用于编辑
    const hasValidDays = menuData.days && Object.keys(menuData.days).some(
      day => menuData.days[day] && menuData.days[day].length > 0
    )
    
    if (hasValidDays) {
      editableMenuContent.value = formatMenuToText(menuData.days)
      console.log('使用结构化days数据')
    } else if (menuData.raw_content) {
      editableMenuContent.value = menuData.raw_content
      console.log('使用raw_content数据')
    } else {
      editableMenuContent.value = '未能解析出菜谱内容'
      console.log('没有找到菜谱内容')
    }

    ElMessage.success('文件上传成功，请确认菜谱内容')
  } else {
    console.error('上传响应格式异常:', result)
    ElMessage.error(result?.message || '上传失败：响应格式异常')
  }
}

const handleUploadError = (error) => {
  ElMessage.error('上传失败: ' + (error.message || '未知错误'))
}

// 将结构化菜谱转换为文本格式
const formatMenuToText = (days) => {
  let text = ''
  for (const [day, meals] of Object.entries(days)) {
    text += `\n${day}\n`
    for (const meal of meals) {
      text += `${meal.meal_type}: ${meal.dishes.join('、')}\n`
    }
  }
  return text.trim()
}

// 重置上传
const resetUpload = () => {
  parsedMenu.value = null
  filePath.value = ''
  editableMenuContent.value = ''
  menuContent.value = ''
}

// 提交文本内容
const submitText = () => {
  if (!menuContent.value.trim()) {
    ElMessage.warning('请输入菜谱内容')
    return
  }

  // 直接显示确认页面
  parsedMenu.value = { raw_content: menuContent.value }
  editableMenuContent.value = menuContent.value
  ElMessage.success('内容已加载，请确认菜谱内容')
}

// 确认并开始分析
const confirmAndAnalyze = async () => {
  if (!editableMenuContent.value.trim()) {
    ElMessage.warning('菜谱内容不能为空')
    return
  }

  isAnalyzing.value = true
  showProgress.value = true
  analysisProgress.value = 0
  analysisStatus.value = ''
  progressText.value = '正在准备数据...'

  try {
    // 先获取默认的LLM配置
    let llmSettings = null
    try {
      const settingsRes = await axios.get('/api/settings/llm/default')
      if (settingsRes.data.success && settingsRes.data.data && !settingsRes.data.data.is_system_default) {
        llmSettings = settingsRes.data.data
      }
    } catch (e) {
      console.log('获取默认配置失败', e)
    }

    if (!llmSettings) {
      ElMessage.error('未配置大模型API，请先前往"模型设置"添加配置')
      showProgress.value = false
      isAnalyzing.value = false
      return
    }

    // 模拟进度
    const progressInterval = setInterval(() => {
      if (analysisProgress.value < 90) {
        analysisProgress.value += Math.random() * 10
        if (analysisProgress.value > 90) analysisProgress.value = 90

        if (analysisProgress.value < 30) {
          progressText.value = '正在读取菜谱数据...'
        } else if (analysisProgress.value < 60) {
          progressText.value = 'AI正在分析营养风险...'
        } else {
          progressText.value = '正在生成优化建议...'
        }
      }
    }, 1000)

    // 使用编辑后的内容进行分析，传递选中的提示词模板ID
    const formData = new FormData()
    formData.append('content', editableMenuContent.value)
    
    // 添加提示词模板ID
    if (selectedPromptTemplateId.value) {
      formData.append('prompt_template_id', selectedPromptTemplateId.value)
    }
    
    const response = await axios.post('/api/analyze/raw', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })

    clearInterval(progressInterval)
    analysisProgress.value = 100
    analysisStatus.value = 'success'
    progressText.value = '分析完成！'

    if (response.data.success) {
      appStore.setCurrentAnalysis(response.data.data)

      setTimeout(() => {
        showProgress.value = false
        router.push('/analysis')
      }, 500)
    } else {
      ElMessage.error(response.data?.message || response.data?.error || '分析失败')
      showProgress.value = false
    }
  } catch (error) {
    analysisStatus.value = 'exception'
    progressText.value = '分析失败'
    ElMessage.error('分析失败: ' + (error.response?.data?.detail || error.message))
    showProgress.value = false
  } finally {
    isAnalyzing.value = false
  }
}

onMounted(() => {
  loadPromptTemplates()
})
</script>

<style scoped>
.upload-page {
  max-width: 900px;
  margin: 0 auto;
}

.upload-page h1 {
  margin-bottom: 8px;
}

.desc {
  color: #666;
  margin-bottom: 24px;
}

.upload-tabs {
  background: white;
  padding: 24px;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.05);
}

.drag-uploader {
  width: 100%;
}

.drag-uploader :deep(.el-upload-dragger) {
  width: 100%;
  height: 280px;
  display: flex;
  column-direction: flex;
  align-items: center;
  justify-content: center;
}

.text-input-area {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.text-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.preview-section {
  margin-top: 32px;
  background: white;
  padding: 24px;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.05);
}

.preview-section h3 {
  margin-bottom: 16px;
  color: #333;
}

.editable-content {
  margin-bottom: 24px;
}

.content-textarea :deep(.el-textarea__inner) {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 14px;
  line-height: 1.6;
}

/* 提示词模板选择器 */
.prompt-selector {
  background: #f5f7fa;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 24px;
}

.selector-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: #333;
  margin-bottom: 12px;
}

.template-radio-group {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.template-radio-group :deep(.el-radio-button__inner) {
  white-space: normal;
  text-align: left;
  padding: 8px 16px;
  height: auto;
  line-height: 1.4;
}

.default-tag {
  margin-left: 4px;
}

.template-desc {
  font-size: 13px;
  color: #666;
  margin-bottom: 8px;
  padding: 8px 12px;
  background: white;
  border-radius: 4px;
  border-left: 3px solid #409eff;
}

.template-actions-row {
  display: flex;
  justify-content: flex-end;
}

.preview-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #eee;
}

.progress-content {
  padding: 20px;
}

.progress-text {
  text-align: center;
  margin-top: 16px;
  color: #666;
}
</style>