<template>
  <div class="analysis-page">
    <div v-if="!appStore.hasAnalysis" class="empty-state">
      <el-empty description="暂无分析报告">
        <el-button type="primary" @click="$router.push('/upload')">
          上传菜谱进行分析
        </el-button>
      </el-empty>
    </div>

    <div v-else class="analysis-content">
      <div class="analysis-header">
        <h1>营养风险评估报告</h1>
        <div class="header-actions">
          <el-dropdown @command="handleDownload">
            <el-button type="primary">
              <el-icon><Download /></el-icon>
              下载报告
              <el-icon class="el-icon--right"><arrow-down /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="markdown">Markdown格式</el-dropdown-item>
                <el-dropdown-item command="word">Word文档</el-dropdown-item>
                <el-dropdown-item command="pdf">PDF文档</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <el-button @click="$router.push('/upload')">
            分析新菜谱
          </el-button>
        </div>
      </div>

      <div class="report-content" v-html="renderedContent"></div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { marked } from 'marked'
import { ElMessage } from 'element-plus'
import { useAppStore } from '../stores/app'
import axios from 'axios'

const appStore = useAppStore()

const renderedContent = computed(() => {
  if (!appStore.currentAnalysis?.detailed_analysis) {
    return ''
  }
  return marked(appStore.currentAnalysis.detailed_analysis)
})

const handleDownload = async (format) => {
  if (!appStore.currentAnalysis?.id) {
    ElMessage.warning('没有可下载的报告')
    return
  }

  try {
    const response = await axios.post(
      `/api/analyze/${appStore.currentAnalysis.id}/download?format=${format}`,
      {},
      { responseType: 'blob' }
    )

    const extMap = {
      markdown: '.md',
      word: '.docx',
      pdf: '.pdf'
    }

    const blob = new Blob([response.data])
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `营养风险评估报告${extMap[format]}`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)

    ElMessage.success('报告下载成功')
  } catch (error) {
    ElMessage.error('下载失败: ' + (error.message || '未知错误'))
  }
}
</script>

<style scoped>
.analysis-page {
  max-width: 1000px;
  margin: 0 auto;
}

.empty-state {
  padding: 100px 0;
}

.analysis-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 2px solid #eee;
}

.analysis-header h1 {
  margin: 0;
  color: #333;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.report-content {
  background: white;
  padding: 40px;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.05);
  line-height: 1.8;
}

.report-content :deep(h1) {
  color: #667eea;
  border-bottom: 3px solid #667eea;
  padding-bottom: 12px;
  margin-bottom: 24px;
}

.report-content :deep(h2) {
  color: #764ba2;
  border-bottom: 2px solid #764ba2;
  padding-bottom: 8px;
  margin-top: 32px;
  margin-bottom: 16px;
}

.report-content :deep(h3) {
  color: #555;
  margin-top: 24px;
  margin-bottom: 12px;
}

.report-content :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 16px 0;
}

.report-content :deep(th),
.report-content :deep(td) {
  border: 1px solid #ddd;
  padding: 12px;
  text-align: left;
}

.report-content :deep(th) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.report-content :deep(tr:nth-child(even)) {
  background: #f8f9ff;
}

.report-content :deep(ul),
.report-content :deep(ol) {
  margin-left: 24px;
  margin-bottom: 16px;
}

.report-content :deep(li) {
  margin-bottom: 8px;
}

.report-content :deep(blockquote) {
  border-left: 4px solid #667eea;
  padding-left: 16px;
  margin-left: 0;
  color: #666;
  background: #f8f9ff;
  padding: 12px 16px;
  border-radius: 0 8px 8px 0;
}

.report-content :deep(code) {
  background: #f5f5f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
}

.report-content :deep(pre) {
  background: #f5f5f5;
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}

.report-content :deep(pre code) {
  background: none;
  padding: 0;
}
</style>
