<template>
  <div class="settings-page">
    <h1>大模型设置</h1>
    <p class="desc">配置AI分析使用的大语言模型API</p>

    <!-- 当前默认模型 -->
    <el-card class="current-setting" v-if="defaultSetting">
      <template #header>
        <div class="card-header">
          <span>当前默认模型</span>
          <el-tag type="success">使用中</el-tag>
        </div>
      </template>
      <div class="setting-info">
        <div class="info-item">
          <label>提供商:</label>
          <span>{{ getProviderName(defaultSetting.provider) }}</span>
        </div>
        <div class="info-item">
          <label>模型:</label>
          <span>{{ defaultSetting.model }}</span>
        </div>
        <div class="info-item">
          <label>API密钥:</label>
          <span>{{ maskApiKey(defaultSetting.api_key) }}</span>
        </div>
      </div>
    </el-card>

    <!-- 内置模型列表 -->
    <el-card class="providers-card">
      <template #header>
        <span>支持的模型提供商</span>
      </template>
      <el-table :data="providers" style="width: 100%">
        <el-table-column prop="name" label="提供商" width="150" />
        <el-table-column prop="models" label="可用模型">
          <template #default="{ row }">
            <el-tag
              v-for="model in row.models.slice(0, 3)"
              :key="model"
              size="small"
              style="margin-right: 8px"
            >
              {{ model }}
            </el-tag>
            <span v-if="row.models.length > 3">+{{ row.models.length - 3 }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="showAddDialog(row)"
            >
              添加配置
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 已保存的配置 -->
    <el-card class="saved-settings">
      <template #header>
        <span>已保存的配置</span>
      </template>
      <el-empty v-if="savedSettings.length === 0" description="暂无保存的配置" />
      <el-table v-else :data="savedSettings" style="width: 100%">
        <el-table-column prop="provider" label="提供商" width="150">
          <template #default="{ row }">
            {{ getProviderName(row.provider) }}
          </template>
        </el-table-column>
        <el-table-column prop="model" label="模型" />
        <el-table-column prop="api_key" label="API密钥">
          <template #default="{ row }">
            {{ maskApiKey(row.api_key) }}
          </template>
        </el-table-column>
        <el-table-column label="默认" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.is_default" type="success">默认</el-tag>
            <el-button
              v-else
              link
              type="primary"
              size="small"
              @click="setAsDefault(row.id)"
            >
              设为默认
            </el-button>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="testSetting(row.id)">
              测试
            </el-button>
            <el-button link type="danger" size="small" @click="deleteSetting(row.id)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 添加配置对话框 -->
    <el-dialog
      v-model="showDialog"
      title="添加模型配置"
      width="500px"
    >
      <el-form :model="form" label-width="100px" :rules="rules" ref="formRef">
        <el-form-item label="提供商" prop="provider">
          <el-select v-model="form.provider" placeholder="选择提供商" style="width: 100%">
            <el-option
              v-for="provider in providers"
              :key="provider.id"
              :label="provider.name"
              :value="provider.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="API密钥" prop="api_key">
          <el-input
            v-model="form.api_key"
            type="password"
            show-password
            placeholder="输入API密钥"
          />
        </el-form-item>

        <el-form-item label="模型" prop="model">
          <el-select v-model="form.model" placeholder="选择模型" style="width: 100%">
            <el-option
              v-for="model in availableModels"
              :key="model"
              :label="model"
              :value="model"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="自定义URL" v-if="form.provider === 'custom'">
          <el-input
            v-model="form.base_url"
            placeholder="https://api.example.com/v1"
          />
        </el-form-item>

        <el-form-item label="温度">
          <el-slider v-model="form.temperature" :min="0" :max="2" :step="0.1" />
        </el-form-item>

        <el-form-item label="最大Token">
          <el-input-number v-model="form.max_tokens" :min="100" :max="8000" :step="100" />
        </el-form-item>

        <el-form-item>
          <el-checkbox v-model="form.is_default">设为默认配置</el-checkbox>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import axios from 'axios'

const providers = ref([])
const savedSettings = ref([])
const defaultSetting = ref(null)
const showDialog = ref(false)
const submitting = ref(false)
const formRef = ref(null)

const form = ref({
  provider: '',
  api_key: '',
  model: '',
  base_url: '',
  temperature: 0.7,
  max_tokens: 4000,
  is_default: false
})

const rules = {
  provider: [{ required: true, message: '请选择提供商', trigger: 'change' }],
  api_key: [{ required: true, message: '请输入API密钥', trigger: 'blur' }],
  model: [{ required: true, message: '请选择模型', trigger: 'change' }]
}

const availableModels = computed(() => {
  const provider = providers.value.find(p => p.id === form.value.provider)
  return provider?.models || []
})

watch(() => form.value.provider, (newVal) => {
  const provider = providers.value.find(p => p.id === newVal)
  if (provider) {
    form.value.model = provider.default_model
    if (newVal !== 'custom') {
      form.value.base_url = provider.base_url
    }
  }
})

onMounted(() => {
  fetchProviders()
  fetchSettings()
})

const fetchProviders = async () => {
  try {
    const response = await axios.get('/api/settings/llm/providers')
    if (response.data.success) {
      providers.value = response.data.data
    }
  } catch (error) {
    ElMessage.error('获取提供商列表失败')
  }
}

const fetchSettings = async () => {
  try {
    const [settingsRes, defaultRes] = await Promise.all([
      axios.get('/api/settings/llm'),
      axios.get('/api/settings/llm/default')
    ])

    if (settingsRes.data.success) {
      console.log('获取到的设置:', settingsRes.data.data)
      savedSettings.value = settingsRes.data.data
    }

    if (defaultRes.data.success) {
      defaultSetting.value = defaultRes.data.data
    }
  } catch (error) {
    ElMessage.error('获取设置失败')
  }
}

const getProviderName = (id) => {
  const provider = providers.value.find(p => p.id === id)
  return provider?.name || id
}

const maskApiKey = (key) => {
  if (!key || key.length < 8) return '****'
  return '*'.repeat(key.length - 4) + key.slice(-4)
}

const showAddDialog = (provider) => {
  form.value = {
    provider: provider.id,
    api_key: '',
    model: provider.default_model,
    base_url: provider.base_url || '',
    temperature: 0.7,
    max_tokens: 4000,
    is_default: savedSettings.value.length === 0
  }
  showDialog.value = true
}

const submitForm = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const response = await axios.post('/api/settings/llm', form.value)
    if (response.data.success) {
      ElMessage.success('配置保存成功')
      showDialog.value = false
      fetchSettings()
    } else {
      ElMessage.error(response.data.message || '保存失败')
    }
  } catch (error) {
    ElMessage.error('保存失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    submitting.value = false
  }
}

const setAsDefault = async (id) => {
  try {
    const setting = savedSettings.value.find(s => s.id === id)
    if (!setting) return

    const response = await axios.put(`/api/settings/llm/${id}`, {
      ...setting,
      is_default: true
    })

    if (response.data.success) {
      ElMessage.success('已设为默认')
      fetchSettings()
    }
  } catch (error) {
    ElMessage.error('设置失败')
  }
}

const testSetting = async (id) => {
  console.log('测试配置, ID:', id)
  if (!id) {
    ElMessage.error('配置ID为空，请刷新页面后重试')
    return
  }
  try {
    const response = await axios.post(`/api/settings/llm/${id}/test`)
    if (response.data.success) {
      ElMessage.success('连接测试成功')
    } else {
      ElMessage.error('连接测试失败')
    }
  } catch (error) {
    console.error('测试失败:', error)
    ElMessage.error('测试失败: ' + (error.response?.data?.detail || error.message))
  }
}

const deleteSetting = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这个配置吗？', '确认删除', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const response = await axios.delete(`/api/settings/llm/${id}`)
    if (response.data.success) {
      ElMessage.success('删除成功')
      fetchSettings()
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}
</script>

<style scoped>
.settings-page {
  max-width: 900px;
  margin: 0 auto;
}

.settings-page h1 {
  margin-bottom: 8px;
}

.desc {
  color: #666;
  margin-bottom: 24px;
}

.current-setting {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.setting-info {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.info-item {
  display: flex;
  gap: 12px;
}

.info-item label {
  color: #666;
  width: 80px;
}

.providers-card,
.saved-settings {
  margin-bottom: 24px;
}
</style>
