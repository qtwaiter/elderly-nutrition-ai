import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'

export const useAppStore = defineStore('app', () => {
  // State
  const stats = ref({
    ingredients_count: 0,
    elderly_count: 0,
    diseases_count: 0
  })

  const currentAnalysis = ref(null)
  const isAnalyzing = ref(false)
  const analysisProgress = ref(0)

  // Getters
  const hasAnalysis = computed(() => !!currentAnalysis.value)

  // Actions
  const fetchStats = async () => {
    try {
      const response = await axios.get('/api/stats')
      if (response.data.success) {
        stats.value = response.data.data
      }
    } catch (error) {
      console.error('获取统计数据失败:', error)
    }
  }

  const setCurrentAnalysis = (analysis) => {
    currentAnalysis.value = analysis
  }

  const clearAnalysis = () => {
    currentAnalysis.value = null
    analysisProgress.value = 0
  }

  const setAnalyzing = (status) => {
    isAnalyzing.value = status
  }

  const setAnalysisProgress = (progress) => {
    analysisProgress.value = progress
  }

  return {
    stats,
    currentAnalysis,
    isAnalyzing,
    analysisProgress,
    hasAnalysis,
    fetchStats,
    setCurrentAnalysis,
    clearAnalysis,
    setAnalyzing,
    setAnalysisProgress
  }
})
