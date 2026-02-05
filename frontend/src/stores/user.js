import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

export const useUserStore = defineStore('user', () => {
  // ============ State ============
  const token = ref(localStorage.getItem('token') || '')
  const userInfo = ref(JSON.parse(localStorage.getItem('userInfo') || 'null'))
  const isLoading = ref(false)

  // ============ Getters ============
  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => userInfo.value?.role === 'admin')
  const username = computed(() => userInfo.value?.username || '')
  const nickname = computed(() => userInfo.value?.nickname || userInfo.value?.username || '')
  const avatar = computed(() => userInfo.value?.avatar || '')

  // ============ Actions ============
  
  // 初始化 axios 请求头
  const initAuthHeader = () => {
    if (token.value) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token.value}`
    } else {
      delete axios.defaults.headers.common['Authorization']
    }
  }

  // 登录
  const login = async (username, password) => {
    isLoading.value = true
    try {
      const response = await axios.post('/api/auth/login-json', {
        username,
        password
      })
      
      if (response.data.success) {
        const { access_token, user } = response.data.data
        token.value = access_token
        userInfo.value = user
        
        // 保存到本地存储
        localStorage.setItem('token', access_token)
        localStorage.setItem('userInfo', JSON.stringify(user))
        
        // 设置 axios 请求头
        initAuthHeader()
        
        ElMessage.success('登录成功')
        return true
      }
    } catch (error) {
      const msg = error.response?.data?.detail || error.response?.data?.message || '登录失败'
      ElMessage.error(msg)
      return false
    } finally {
      isLoading.value = false
    }
  }

  // 注册
  const register = async (userData) => {
    isLoading.value = true
    try {
      const response = await axios.post('/api/auth/register', userData)
      
      if (response.data.success) {
        const { access_token, user } = response.data.data
        token.value = access_token
        userInfo.value = user
        
        // 保存到本地存储
        localStorage.setItem('token', access_token)
        localStorage.setItem('userInfo', JSON.stringify(user))
        
        // 设置 axios 请求头
        initAuthHeader()
        
        ElMessage.success('注册成功')
        return true
      }
    } catch (error) {
      const msg = error.response?.data?.detail || error.response?.data?.message || '注册失败'
      ElMessage.error(msg)
      return false
    } finally {
      isLoading.value = false
    }
  }

  // 获取当前用户信息
  const fetchUserInfo = async () => {
    if (!token.value) return false
    
    try {
      const response = await axios.get('/api/auth/me')
      if (response.data.success) {
        userInfo.value = response.data.data
        localStorage.setItem('userInfo', JSON.stringify(response.data.data))
        return true
      }
    } catch (error) {
      // Token 无效，清除登录状态
      if (error.response?.status === 401) {
        logout()
      }
      return false
    }
  }

  // 更新用户信息
  const updateProfile = async (profileData) => {
    try {
      const response = await axios.put('/api/auth/me', profileData)
      if (response.data.success) {
        userInfo.value = response.data.data
        localStorage.setItem('userInfo', JSON.stringify(response.data.data))
        ElMessage.success('更新成功')
        return true
      }
    } catch (error) {
      const msg = error.response?.data?.detail || '更新失败'
      ElMessage.error(msg)
      return false
    }
  }

  // 修改密码
  const changePassword = async (oldPassword, newPassword) => {
    try {
      const response = await axios.post('/api/auth/change-password', {
        old_password: oldPassword,
        new_password: newPassword
      })
      if (response.data.success) {
        ElMessage.success('密码修改成功')
        return true
      }
    } catch (error) {
      const msg = error.response?.data?.detail || '修改失败'
      ElMessage.error(msg)
      return false
    }
  }

  // 登出
  const logout = () => {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('userInfo')
    delete axios.defaults.headers.common['Authorization']
    ElMessage.success('已退出登录')
  }

  // 检查登录状态
  const checkAuth = async () => {
    if (!token.value) return false
    return await fetchUserInfo()
  }

  // 初始化
  const init = () => {
    initAuthHeader()
  }

  return {
    // State
    token,
    userInfo,
    isLoading,
    // Getters
    isLoggedIn,
    isAdmin,
    username,
    nickname,
    avatar,
    // Actions
    login,
    register,
    fetchUserInfo,
    updateProfile,
    changePassword,
    logout,
    checkAuth,
    init
  }
})
