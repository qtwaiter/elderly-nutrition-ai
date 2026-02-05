<template>
  <div class="dishes-container">
    <div class="page-header">
      <h1>菜品库管理</h1>
      <p class="subtitle">管理食堂可用的{{ stats.total }}道菜品，支持分类筛选、标签筛选和搜索</p>
    </div>

    <el-row :gutter="20" class="stats-row">
      <el-col :span="6" v-for="tag in tagStats" :key="tag.id">
        <el-card shadow="hover" class="stat-card" :class="tag.id">
          <div class="stat-number">{{ tag.count }}</div>
          <div class="stat-label">{{ tag.name }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="action-bar">
      <el-row :gutter="15" align="middle">
        <el-col :span="4">
          <el-select v-model="selectedCategory" placeholder="全部分类" clearable @change="handleFilter">
            <el-option label="全部分类" value="" />
            <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-col>
        <el-col :span="4">
          <el-select v-model="selectedTag" placeholder="全部标签" clearable @change="handleFilter">
            <el-option label="全部标签" value="" />
            <el-option v-for="tag in allTags" :key="tag.id" :label="tag.name" :value="tag.id" />
          </el-select>
        </el-col>
        <el-col :span="6">
          <el-input v-model="searchKeyword" placeholder="搜索菜品名称" clearable @input="handleSearch">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-col>
        <el-col :span="10" style="text-align: right">
          <el-button @click="handleExport" :loading="exportLoading">
            <el-icon><Download /></el-icon> 导出
          </el-button>
          <el-button @click="handleBackup" :loading="backupLoading">
            <el-icon><FolderAdd /></el-icon> 备份
          </el-button>
          <el-button @click="showRestoreDialog">
            <el-icon><FolderOpened /></el-icon> 恢复
          </el-button>
          <el-button type="primary" @click="showAddDialog"><el-icon><Plus /></el-icon> 添加菜品</el-button>
        </el-col>
      </el-row>
    </el-card>

    <el-card class="table-card">
      <el-table :data="dishes" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="name" label="菜品名称" min-width="150">
          <template #default="{ row }"><span class="dish-name">{{ row.name }}</span></template>
        </el-table-column>
        <el-table-column prop="category_name" label="分类" width="100">
          <template #default="{ row }">
            <el-tag :type="getCategoryTagType(row.category)">{{ row.category_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="tags" label="标签" width="150">
          <template #default="{ row }">
            <el-tag v-for="tag in row.tags" :key="tag" :type="getTagType(tag)" size="small" class="tag-item">
              {{ getTagName(tag) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="菜品介绍" min-width="250" show-overflow-tooltip />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="showEditDialog(row)">编辑</el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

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

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑菜品' : '添加菜品'" width="500px" :close-on-click-modal="false">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="菜品名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入菜品名称" maxlength="50" show-word-limit />
        </el-form-item>
        <el-form-item label="分类" prop="category">
          <el-select v-model="form.category" placeholder="请选择分类" style="width: 100%">
            <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="标签" prop="tags">
          <el-checkbox-group v-model="form.tags">
            <el-checkbox v-for="tag in allTags" :key="tag.id" :label="tag.id">
              <el-tag :type="tag.color === 'success' ? 'success' : tag.color === 'warning' ? 'warning' : tag.color === 'danger' ? 'danger' : 'info'" size="small">{{ tag.name }}</el-tag>
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="菜品介绍" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入菜品介绍" maxlength="500" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitLoading">{{ isEdit ? '保存' : '添加' }}</el-button>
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

const dishes = ref([])
const categories = ref([])
const allTags = ref([])
const stats = ref({ total: 0, recommended: 0, moderate: 0, limited: 0, not_recommended: 0, categories: [] })
const loading = ref(false)
const submitLoading = ref(false)
const exportLoading = ref(false)
const backupLoading = ref(false)
const backupList = ref([])
const selectedCategory = ref('')
const selectedTag = ref('')
const searchKeyword = ref('')
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const dialogVisible = ref(false)
const isEdit = ref(false)
const restoreDialogVisible = ref(false)
const formRef = ref(null)
const form = reactive({ name: '', category: '', tags: [], description: '' })

const rules = {
  name: [{ required: true, message: '请输入菜品名称', trigger: 'blur' }],
  category: [{ required: true, message: '请选择分类', trigger: 'change' }],
  tags: [{ required: true, message: '请选择标签', trigger: 'change' }]
}

const tagStats = computed(() => [
  { id: 'recommended', name: '推荐', count: stats.value.recommended },
  { id: 'moderate', name: '适量', count: stats.value.moderate },
  { id: 'limited', name: '限制', count: stats.value.limited },
  { id: 'not_recommended', name: '不建议', count: stats.value.not_recommended }
])

const getCategoryTagType = (category) => {
  const types = { main: 'primary', soup: 'success', vegetable: 'warning', half_meat: 'info', meat: 'danger', set_meal: '', other: 'info' }
  return types[category] || 'info'
}

const getTagType = (tagId) => {
  const types = { recommended: 'success', moderate: 'warning', limited: 'danger', not_recommended: 'info' }
  return types[tagId] || 'info'
}

const getTagName = (tagId) => {
  const tag = allTags.value.find(t => t.id === tagId)
  return tag ? tag.name : tagId
}

const fetchDishes = async () => {
  loading.value = true
  try {
    const params = new URLSearchParams({ page: currentPage.value, page_size: pageSize.value })
    if (selectedCategory.value) params.append('category', selectedCategory.value)
    if (selectedTag.value) params.append('tag', selectedTag.value)
    if (searchKeyword.value) params.append('search', searchKeyword.value)
    const res = await axios.get(`${API_BASE}/dishes?${params}`)
    if (res.data.success) { dishes.value = res.data.data.dishes; total.value = res.data.data.total }
  } catch (err) { ElMessage.error('获取菜品列表失败') }
  finally { loading.value = false }
}

const fetchCategories = async () => {
  try {
    const res = await axios.get(`${API_BASE}/dishes/categories`)
    if (res.data.success) categories.value = res.data.data
  } catch (err) { console.error('获取分类失败:', err) }
}

const fetchTags = async () => {
  try {
    const res = await axios.get(`${API_BASE}/dishes/tags`)
    if (res.data.success) allTags.value = res.data.data
  } catch (err) { console.error('获取标签失败:', err) }
}

const fetchStats = async () => {
  try {
    const res = await axios.get(`${API_BASE}/dishes/stats`)
    if (res.data.success) stats.value = res.data.data
  } catch (err) { console.error('获取统计失败:', err) }
}

const handleFilter = () => { currentPage.value = 1; fetchDishes() }
let searchTimer = null
const handleSearch = () => { clearTimeout(searchTimer); searchTimer = setTimeout(() => { currentPage.value = 1; fetchDishes() }, 300) }
const handleSizeChange = () => { currentPage.value = 1; fetchDishes() }
const handlePageChange = () => { fetchDishes() }

const showAddDialog = () => { isEdit.value = false; form.name = ''; form.category = ''; form.tags = []; form.description = ''; dialogVisible.value = true }
const showEditDialog = (row) => { isEdit.value = true; form.name = row.name; form.category = row.category; form.tags = [...row.tags]; form.description = row.description; dialogVisible.value = true }

const handleSubmit = async () => {
  try {
    await formRef.value.validate()
    submitLoading.value = true
    if (isEdit.value) {
      const res = await axios.put(`${API_BASE}/dishes/${form.name}`, form)
      if (res.data.success) { ElMessage.success('更新成功'); dialogVisible.value = false; fetchDishes(); fetchStats() }
      else { ElMessage.error(res.data.message || '更新失败') }
    } else {
      const res = await axios.post(`${API_BASE}/dishes`, form)
      if (res.data.success) { ElMessage.success('添加成功'); dialogVisible.value = false; fetchDishes(); fetchStats() }
      else { ElMessage.error(res.data.message || '添加失败') }
    }
  } catch (err) { if (err.response?.data?.message) ElMessage.error(err.response.data.message) }
  finally { submitLoading.value = false }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要删除菜品 "${row.name}" 吗？`, '确认删除', { type: 'warning' })
    const res = await axios.delete(`${API_BASE}/dishes/${row.name}`)
    if (res.data.success) { ElMessage.success('删除成功'); fetchDishes(); fetchStats() }
    else { ElMessage.error(res.data.message || '删除失败') }
  } catch (err) { if (err !== 'cancel') ElMessage.error('删除失败') }
}

// 导出数据
const handleExport = async () => {
  try {
    exportLoading.value = true
    const res = await axios.get(`${API_BASE}/dishes/export`)
    if (res.data.success) {
      const data = res.data.data
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `dishes_export_${new Date().toISOString().slice(0, 10)}.json`
      link.click()
      URL.revokeObjectURL(url)
      ElMessage.success(`导出成功，共 ${data.total_count} 道菜品数据`)
    }
  } catch (err) { ElMessage.error('导出失败') }
  finally { exportLoading.value = false }
}

// 备份数据
const handleBackup = async () => {
  try {
    backupLoading.value = true
    const res = await axios.post(`${API_BASE}/dishes/backup`)
    if (res.data.success) { ElMessage.success(`备份成功: ${res.data.data.backup_file}`) }
  } catch (err) { ElMessage.error('备份失败') }
  finally { backupLoading.value = false }
}

// 显示恢复对话框
const showRestoreDialog = async () => {
  restoreDialogVisible.value = true
  try {
    backupLoading.value = true
    const res = await axios.get(`${API_BASE}/dishes/backups`)
    if (res.data.success) { backupList.value = res.data.data.backups || [] }
  } catch (err) { ElMessage.error('获取备份列表失败') }
  finally { backupLoading.value = false }
}

// 恢复数据
const handleRestore = async (filename) => {
  try {
    await ElMessageBox.confirm(`确定要从备份 "${filename}" 恢复吗？当前数据将自动备份。`, '确认恢复', { type: 'warning' })
    const res = await axios.post(`${API_BASE}/dishes/restore?file_path=${encodeURIComponent(filename)}`)
    if (res.data.success) { ElMessage.success(res.data.message); restoreDialogVisible.value = false; fetchDishes(); fetchStats() }
  } catch (err) { if (err !== 'cancel') ElMessage.error('恢复失败') }
}

onMounted(() => { fetchCategories(); fetchTags(); fetchStats(); fetchDishes() })
</script>

<style scoped>
.dishes-container { padding: 20px; }
.page-header { margin-bottom: 20px; }
.page-header h1 { margin: 0; font-size: 24px; color: #303133; }
.subtitle { margin: 8px 0 0; color: #909399; font-size: 14px; }
.stats-row { margin-bottom: 20px; }
.stat-card { text-align: center; transition: all 0.3s; }
.stat-card.recommended { border-left: 4px solid #67c23a; }
.stat-card.moderate { border-left: 4px solid #e6a23c; }
.stat-card.limited { border-left: 4px solid #f56c6c; }
.stat-card.not_recommended { border-left: 4px solid #909399; }
.stat-number { font-size: 32px; font-weight: bold; color: #409EFF; }
.stat-label { color: #909399; font-size: 14px; margin-top: 8px; }
.action-bar { margin-bottom: 20px; }
.table-card { margin-bottom: 20px; }
.dish-name { font-weight: 500; }
.tag-item { margin-right: 4px; }
.pagination-container { display: flex; justify-content: flex-end; margin-top: 20px; }
</style>
