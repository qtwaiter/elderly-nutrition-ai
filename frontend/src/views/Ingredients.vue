<template>
  <div class="ingredients-container">
    <div class="page-header">
      <h1>食材管理</h1>
      <p class="subtitle">管理食堂可用的{{ stats.total }}种食材，支持分类筛选、搜索和增删改</p>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-number">{{ stats.total }}</div>
          <div class="stat-label">食材总数</div>
        </el-card>
      </el-col>
      <el-col :span="6" v-for="cat in topCategories" :key="cat.id">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-number">{{ cat.count }}</div>
          <div class="stat-label">{{ cat.name }}</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 操作栏 -->
    <el-card class="操作栏">
      <el-row :gutter="15" align="middle">
        <el-col :span="5">
          <el-select v-model="selectedCategory" placeholder="全部分类" clearable @change="handleFilter">
            <el-option label="全部分类" value="" />
            <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-col>
        <el-col :span="5">
          <el-input v-model="searchKeyword" placeholder="搜索食材名称" clearable @input="handleSearch">
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-col>
        <el-col :span="14" style="text-align: right">
          <el-button @click="handleExport" :loading="exportLoading">
            <el-icon><Download /></el-icon> 导出
          </el-button>
          <el-button @click="handleBackup" :loading="backupLoading">
            <el-icon><FolderAdd /></el-icon> 备份
          </el-button>
          <el-button @click="showRestoreDialog">
            <el-icon><FolderOpened /></el-icon> 恢复
          </el-button>
          <el-button type="primary" @click="showAddDialog">
            <el-icon><Plus /></el-icon> 添加食材
          </el-button>
        </el-col>
      </el-row>
    </el-card>

    <!-- 食材表格 -->
    <el-card class="table-card">
      <el-table :data="ingredients" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="id" label="编号" width="80" />
        <el-table-column prop="name" label="食材名称" min-width="150">
          <template #default="{ row }">
            <span class="ingredient-name">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="category_name" label="分类" width="120">
          <template #default="{ row }">
            <el-tag :type="getCategoryTagType(row.category)">{{ row.category_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="tags" label="标签" min-width="200">
          <template #default="{ row }">
            <div class="tags-container">
              <el-tag v-for="tag in row.tags.slice(0, 4)" :key="tag" size="small" class="tag-item">
                {{ tag }}
              </el-tag>
              <el-tag v-if="row.tags.length > 4" size="small" type="info">
                +{{ row.tags.length - 4 }}
              </el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="showEditDialog(row)">
              编辑
            </el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- 添加/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑食材' : '添加食材'"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="食材名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入食材名称" maxlength="50" show-word-limit />
        </el-form-item>
        <el-form-item label="分类" prop="category">
          <el-select v-model="form.category" placeholder="请选择分类" style="width: 100%">
            <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="标签">
          <el-select
            v-model="form.tags"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="选择或输入标签"
            style="width: 100%"
          >
            <el-option v-for="tag in allTags" :key="tag" :label="tag" :value="tag" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitLoading">
          {{ isEdit ? '保存' : '添加' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 恢复对话框 -->
    <el-dialog v-model="restoreDialogVisible" title="从备份恢复" width="500px">
      <el-table :data="backupList" v-loading="backupLoading" max-height="300">
        <el-table-column prop="filename" label="备份文件" min-width="200" />
        <el-table-column prop="created_time" label="创建时间" width="160" />
        <el-table-column prop="size" label="大小" width="80">
          <template #default="{ row }">
            {{ (row.size / 1024).toFixed(1) }}KB
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handleRestore(row.filename)">
              恢复
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="restoreDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, Download, FolderAdd, FolderOpened } from '@element-plus/icons-vue'
import axios from 'axios'

const API_BASE = '/api'

// 数据
const ingredients = ref([])
const categories = ref([])
const allTags = ref([])
const stats = ref({ total: 0, categories: [] })
const loading = ref(false)
const submitLoading = ref(false)
const exportLoading = ref(false)
const backupLoading = ref(false)
const backupList = ref([])

// 查询条件
const selectedCategory = ref('')
const searchKeyword = ref('')
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

// 对话框
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref(null)
const restoreDialogVisible = ref(false)
const form = reactive({
  name: '',
  category: '',
  tags: []
})

const rules = {
  name: [
    { required: true, message: '请输入食材名称', trigger: 'blur' },
    { min: 1, max: 50, message: '长度在 1-50 个字符', trigger: 'blur' }
  ],
  category: [
    { required: true, message: '请选择分类', trigger: 'change' }
  ]
}

// 计算属性
const topCategories = computed(() => {
  return stats.value.categories.slice(0, 3)
})

// 方法
const fetchIngredients = async () => {
  loading.value = true
  try {
    const params = new URLSearchParams({
      page: currentPage.value,
      page_size: pageSize.value
    })
    if (selectedCategory.value) params.append('category', selectedCategory.value)
    if (searchKeyword.value) params.append('search', searchKeyword.value)
    
    const res = await axios.get(`${API_BASE}/ingredients?${params}`)
    if (res.data.success) {
      ingredients.value = res.data.data.ingredients
      total.value = res.data.data.total
    }
  } catch (err) {
    ElMessage.error('获取食材列表失败')
  } finally {
    loading.value = false
  }
}

const fetchCategories = async () => {
  try {
    const res = await axios.get(`${API_BASE}/ingredients/categories`)
    if (res.data.success) {
      categories.value = res.data.data
    }
  } catch (err) {
    console.error('获取分类失败:', err)
  }
}

const fetchTags = async () => {
  try {
    const res = await axios.get(`${API_BASE}/ingredients/tags`)
    if (res.data.success) {
      allTags.value = res.data.data
    }
  } catch (err) {
    console.error('获取标签失败:', err)
  }
}

const fetchStats = async () => {
  try {
    const res = await axios.get(`${API_BASE}/ingredients/stats`)
    if (res.data.success) {
      stats.value = res.data.data
    }
  } catch (err) {
    console.error('获取统计失败:', err)
  }
}

const handleFilter = () => {
  currentPage.value = 1
  fetchIngredients()
}

let searchTimer = null
const handleSearch = () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    currentPage.value = 1
    fetchIngredients()
  }, 300)
}

const handleSizeChange = () => {
  currentPage.value = 1
  fetchIngredients()
}

const handlePageChange = () => {
  fetchIngredients()
}

const getCategoryTagType = (category) => {
  const types = {
    vegetables: 'success',
    meat: 'danger',
    seafood: 'primary',
    tofu: 'warning',
    dry_goods: 'info',
    grains: '',
    eggs_dairy: '',
    fruits: ''
  }
  return types[category] || ''
}

const showAddDialog = () => {
  isEdit.value = false
  form.name = ''
  form.category = ''
  form.tags = []
  dialogVisible.value = true
}

const showEditDialog = (row) => {
  isEdit.value = true
  form.name = row.name
  form.category = row.category
  form.tags = [...row.tags]
  dialogVisible.value = true
}

const handleSubmit = async () => {
  try {
    await formRef.value.validate()
    submitLoading.value = true
    
    if (isEdit.value) {
      const res = await axios.put(`${API_BASE}/ingredients/${form.name}`, {
        name: form.name,
        category: form.category,
        tags: form.tags
      })
      if (res.data.success) {
        ElMessage.success('更新成功')
        dialogVisible.value = false
        fetchIngredients()
        fetchStats()
      } else {
        ElMessage.error(res.data.message || '更新失败')
      }
    } else {
      const res = await axios.post(`${API_BASE}/ingredients`, {
        name: form.name,
        category: form.category,
        tags: form.tags
      })
      if (res.data.success) {
        ElMessage.success('添加成功')
        dialogVisible.value = false
        fetchIngredients()
        fetchStats()
      } else {
        ElMessage.error(res.data.message || '添加失败')
      }
    }
  } catch (err) {
    if (err.response?.data?.message) {
      ElMessage.error(err.response.data.message)
    }
  } finally {
    submitLoading.value = false
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除食材 "${row.name}" 吗？`,
      '确认删除',
      { type: 'warning' }
    )
    
    const res = await axios.delete(`${API_BASE}/ingredients/${row.name}`)
    if (res.data.success) {
      ElMessage.success('删除成功')
      fetchIngredients()
      fetchStats()
    } else {
      ElMessage.error(res.data.message || '删除失败')
    }
  } catch (err) {
    if (err !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 导出数据
const handleExport = async () => {
  try {
    exportLoading.value = true
    const res = await axios.get(`${API_BASE}/ingredients/export`)
    if (res.data.success) {
      const data = res.data.data
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `ingredients_export_${new Date().toISOString().slice(0, 10)}.json`
      link.click()
      URL.revokeObjectURL(url)
      ElMessage.success(`导出成功，共 ${data.total_count} 条食材数据`)
    }
  } catch (err) {
    ElMessage.error('导出失败')
  } finally {
    exportLoading.value = false
  }
}

// 备份数据
const handleBackup = async () => {
  try {
    backupLoading.value = true
    const res = await axios.post(`${API_BASE}/ingredients/backup`)
    if (res.data.success) {
      ElMessage.success(`备份成功: ${res.data.data.backup_file}`)
    }
  } catch (err) {
    ElMessage.error('备份失败')
  } finally {
    backupLoading.value = false
  }
}

// 显示恢复对话框
const showRestoreDialog = async () => {
  restoreDialogVisible.value = true
  try {
    backupLoading.value = true
    const res = await axios.get(`${API_BASE}/ingredients/backups`)
    if (res.data.success) {
      backupList.value = res.data.data.backups || []
    }
  } catch (err) {
    ElMessage.error('获取备份列表失败')
  } finally {
    backupLoading.value = false
  }
}

// 恢复数据
const handleRestore = async (filename) => {
  try {
    await ElMessageBox.confirm(
      `确定要从备份 "${filename}" 恢复吗？当前数据将自动备份。`,
      '确认恢复',
      { type: 'warning' }
    )
    
    const res = await axios.post(`${API_BASE}/ingredients/restore?file_path=${encodeURIComponent(filename)}`)
    if (res.data.success) {
      ElMessage.success(res.data.message)
      restoreDialogVisible.value = false
      fetchIngredients()
      fetchStats()
    }
  } catch (err) {
    if (err !== 'cancel') {
      ElMessage.error('恢复失败')
    }
  }
}

onMounted(() => {
  fetchCategories()
  fetchTags()
  fetchStats()
  fetchIngredients()
})
</script>

<style scoped>
.ingredients-container {
  padding: 20px;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h1 {
  margin: 0;
  font-size: 24px;
  color: #303133;
}

.subtitle {
  margin: 8px 0 0;
  color: #909399;
  font-size: 14px;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  text-align: center;
}

.stat-number {
  font-size: 32px;
  font-weight: bold;
  color: #409EFF;
}

.stat-label {
  color: #909399;
  font-size: 14px;
  margin-top: 8px;
}

.操作栏 {
  margin-bottom: 20px;
}

.table-card {
  margin-bottom: 20px;
}

.ingredient-name {
  font-weight: 500;
}

.tags-container {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.tag-item {
  margin-right: 4px;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}
</style>
