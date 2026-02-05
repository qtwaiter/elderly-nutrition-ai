<template>
  <div class="login-page">
    <div class="login-container">
      <div class="login-left">
        <div class="brand">
          <el-icon :size="48" color="#667eea"><Food /></el-icon>
          <h1>AI养老食堂</h1>
          <p class="subtitle">菜谱营养风险评估系统</p>
        </div>
        <div class="features">
          <div class="feature-item">
            <el-icon :size="24" color="#667eea"><CircleCheck /></el-icon>
            <span>智能营养风险分析</span>
          </div>
          <div class="feature-item">
            <el-icon :size="24" color="#667eea"><CircleCheck /></el-icon>
            <span>个性化饮食建议</span>
          </div>
          <div class="feature-item">
            <el-icon :size="24" color="#667eea"><CircleCheck /></el-icon>
            <span>多维度健康评估</span>
          </div>
        </div>
      </div>
      
      <div class="login-right">
        <div class="login-box">
          <h2>{{ isRegister ? '注册账号' : '欢迎登录' }}</h2>
          <p class="login-desc">{{ isRegister ? '创建新账号开始使用' : '登录以访问系统' }}</p>
          
          <el-form
            ref="formRef"
            :model="form"
            :rules="rules"
            class="login-form"
            @keyup.enter="handleSubmit"
          >
            <el-form-item prop="username">
              <el-input
                v-model="form.username"
                placeholder="用户名"
                :prefix-icon="User"
                size="large"
              />
            </el-form-item>
            
            <el-form-item prop="nickname" v-if="isRegister">
              <el-input
                v-model="form.nickname"
                placeholder="昵称（可选）"
                :prefix-icon="UserFilled"
                size="large"
              />
            </el-form-item>
            
            <el-form-item prop="email" v-if="isRegister">
              <el-input
                v-model="form.email"
                placeholder="邮箱（可选）"
                :prefix-icon="Message"
                size="large"
              />
            </el-form-item>
            
            <el-form-item prop="password">
              <el-input
                v-model="form.password"
                type="password"
                placeholder="密码"
                :prefix-icon="Lock"
                size="large"
                show-password
              />
            </el-form-item>
            
            <el-form-item prop="confirmPassword" v-if="isRegister">
              <el-input
                v-model="form.confirmPassword"
                type="password"
                placeholder="确认密码"
                :prefix-icon="Lock"
                size="large"
                show-password
              />
            </el-form-item>
            
            <el-form-item>
              <el-button
                type="primary"
                size="large"
                class="submit-btn"
                :loading="userStore.isLoading"
                @click="handleSubmit"
              >
                {{ isRegister ? '注册' : '登录' }}
              </el-button>
            </el-form-item>
          </el-form>
          
          <div class="login-footer">
            <el-link type="primary" @click="toggleMode">
              {{ isRegister ? '已有账号？去登录' : '还没有账号？去注册' }}
            </el-link>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, UserFilled, Message, Food, CircleCheck } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref()
const isRegister = ref(false)

const form = reactive({
  username: '',
  password: '',
  nickname: '',
  email: '',
  confirmPassword: ''
})

const validateConfirmPassword = (rule, value, callback) => {
  if (isRegister.value && value !== form.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度3-50个字符', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 50, message: '密码长度至少6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur', when: () => isRegister.value },
    { validator: validateConfirmPassword, trigger: 'blur', when: () => isRegister.value }
  ]
}

const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  let success = false

  if (isRegister.value) {
    success = await userStore.register({
      username: form.username,
      password: form.password,
      nickname: form.nickname,
      email: form.email
    })
  } else {
    success = await userStore.login(form.username, form.password)
  }

  if (success) {
    router.push('/')
  }
}

const toggleMode = () => {
  isRegister.value = !isRegister.value
  formRef.value?.resetFields()
  form.confirmPassword = ''
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
}

.login-container {
  display: flex;
  width: 900px;
  min-height: 500px;
  background: #fff;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.login-left {
  flex: 1;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  padding: 60px 40px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  color: #fff;
}

.brand {
  text-align: center;
  margin-bottom: 50px;
}

.brand h1 {
  font-size: 28px;
  margin: 16px 0 8px;
  font-weight: 600;
}

.subtitle {
  font-size: 16px;
  opacity: 0.8;
}

.features {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 14px;
  opacity: 0.9;
}

.login-right {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
}

.login-box {
  width: 100%;
  max-width: 320px;
}

.login-box h2 {
  font-size: 24px;
  font-weight: 600;
  color: #1a1a2e;
  margin-bottom: 8px;
  text-align: center;
}

.login-desc {
  color: #666;
  font-size: 14px;
  text-align: center;
  margin-bottom: 30px;
}

.login-form :deep(.el-input__inner) {
  height: 44px;
}

.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 16px;
  border-radius: 8px;
}

.login-footer {
  text-align: center;
  margin-top: 20px;
}

@media (max-width: 768px) {
  .login-container {
    flex-direction: column;
    width: 100%;
    max-width: 400px;
  }
  
  .login-left {
    padding: 40px 30px;
  }
  
  .brand h1 {
    font-size: 24px;
  }
  
  .features {
    display: none;
  }
}
</style>
