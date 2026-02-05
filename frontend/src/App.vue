<template>
  <div class="app-container">
    <template v-if="!isLoginPage">
      <el-container>
        <el-aside width="220px" class="sidebar">
          <div class="logo">
            <el-icon :size="32" color="#667eea"><Food /></el-icon>
            <span class="logo-text">AI营养评估</span>
          </div>
          <el-menu
            :default-active="$route.path"
            router
            class="menu"
            background-color="#1a1a2e"
            text-color="#fff"
            active-text-color="#667eea"
          >
            <el-menu-item index="/">
              <el-icon><HomeFilled /></el-icon>
              <span>首页</span>
            </el-menu-item>
            <el-menu-item index="/upload">
              <el-icon><UploadFilled /></el-icon>
              <span>上传菜谱</span>
            </el-menu-item>
            <el-menu-item index="/analysis">
              <el-icon><DocumentChecked /></el-icon>
              <span>分析报告</span>
            </el-menu-item>
            <el-menu-item index="/prompts">
              <el-icon><EditPen /></el-icon>
              <span>提示词模板</span>
            </el-menu-item>
            <el-menu-item index="/ingredients">
              <el-icon><Food /></el-icon>
              <span>食材管理</span>
            </el-menu-item>
            <el-menu-item index="/dishes">
              <el-icon><Dish /></el-icon>
              <span>菜品库</span>
            </el-menu-item>
            <el-menu-item index="/dish-suggest">
              <el-icon><DishDot /></el-icon>
              <span>菜品建议</span>
            </el-menu-item>
            <el-menu-item index="/health-data">
              <el-icon><FirstAidKit /></el-icon>
              <span>健康数据</span>
            </el-menu-item>
            <el-menu-item index="/settings">
              <el-icon><Setting /></el-icon>
              <span>模型设置</span>
            </el-menu-item>
            <el-menu-item index="/users" v-if="userStore.isAdmin">
              <el-icon><UserFilled /></el-icon>
              <span>用户管理</span>
            </el-menu-item>
          </el-menu>
          
          <!-- 用户信息区 -->
          <div class="user-section">
            <el-dropdown trigger="click" @command="handleUserCommand">
              <div class="user-info">
                <el-avatar :size="32" :src="userStore.avatar">
                  {{ userStore.username.charAt(0).toUpperCase() }}
                </el-avatar>
                <div class="user-details">
                  <span class="user-name">{{ userStore.nickname }}</span>
                  <span class="user-role">{{ userStore.isAdmin ? '管理员' : '操作员' }}</span>
                </div>
                <el-icon class="dropdown-icon"><ArrowDown /></el-icon>
              </div>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="profile">
                    <el-icon><User /></el-icon> 个人资料
                  </el-dropdown-item>
                  <el-dropdown-item command="password">
                    <el-icon><Lock /></el-icon> 修改密码
                  </el-dropdown-item>
                  <el-dropdown-item divided command="logout">
                    <el-icon><SwitchButton /></el-icon> 退出登录
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
          
          <div class="sidebar-footer">
            <p>AI养老食堂菜谱评估</p>
            <p class="version">v1.0.0</p>
          </div>
        </el-aside>

        <el-main class="main-content">
          <router-view />
        </el-main>
      </el-container>
    </template>
    
    <template v-else>
      <router-view />
    </template>
  </div>
  
  <!-- 修改密码弹窗 -->
  <el-dialog v-model="passwordDialogVisible" title="修改密码" width="400px">
    <el-form :model="passwordForm" :rules="passwordRules" ref="passwordFormRef" label-width="100px">
      <el-form-item label="旧密码" prop="oldPassword">
        <el-input v-model="passwordForm.oldPassword" type="password" show-password />
      </el-form-item>
      <el-form-item label="新密码" prop="newPassword">
        <el-input v-model="passwordForm.newPassword" type="password" show-password />
      </el-form-item>
      <el-form-item label="确认密码" prop="confirmPassword">
        <el-input v-model="passwordForm.confirmPassword" type="password" show-password />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="passwordDialogVisible = false">取消</el-button>
      <el-button type="primary" :loading="changingPassword" @click="handleChangePassword">确定</el-button>
    </template>
  </el-dialog>
  
  <!-- 个人资料弹窗 -->
  <el-dialog v-model="profileDialogVisible" title="个人资料" width="400px">
    <el-form :model="profileForm" ref="profileFormRef" label-width="80px">
      <el-form-item label="用户名">
        <el-input v-model="profileForm.username" disabled />
      </el-form-item>
      <el-form-item label="昵称">
        <el-input v-model="profileForm.nickname" placeholder="设置昵称" />
      </el-form-item>
      <el-form-item label="邮箱">
        <el-input v-model="profileForm.email" placeholder="设置邮箱" />
      </el-form-item>
      <el-form-item label="手机号">
        <el-input v-model="profileForm.phone" placeholder="设置手机号" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="profileDialogVisible = false">取消</el-button>
      <el-button type="primary" :loading="updatingProfile" @click="handleUpdateProfile">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, onMounted, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAppStore } from './stores/app'
import { useUserStore } from './stores/user'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Food, HomeFilled, UploadFilled, DocumentChecked, EditPen, Setting, 
  Dish, DishDot, FirstAidKit, UserFilled, ArrowDown, User, Lock, SwitchButton 
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const appStore = useAppStore()
const userStore = useUserStore()

const isLoginPage = computed(() => route.path === '/login')

// 密码修改相关
const passwordDialogVisible = ref(false)
const changingPassword = ref(false)
const passwordFormRef = ref()
const passwordForm = reactive({
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})

const validateConfirmPassword = (rule, value, callback) => {
  if (value !== passwordForm.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const passwordRules = {
  oldPassword: [{ required: true, message: '请输入旧密码', trigger: 'blur' }],
  newPassword: [{ required: true, message: '请输入新密码', trigger: 'blur' }, { min: 6, message: '密码至少6位', trigger: 'blur' }],
  confirmPassword: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

// 个人资料相关
const profileDialogVisible = ref(false)
const updatingProfile = ref(false)
const profileFormRef = ref()
const profileForm = reactive({
  username: '',
  nickname: '',
  email: '',
  phone: ''
})

const handleUserCommand = async (command) => {
  if (command === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '确认', {
        confirmButtonText: '退出',
        cancelButtonText: '取消',
        type: 'warning'
      })
      userStore.logout()
      router.push('/login')
    } catch (error) {
      // 取消
    }
  } else if (command === 'password') {
    passwordForm.oldPassword = ''
    passwordForm.newPassword = ''
    passwordForm.confirmPassword = ''
    passwordDialogVisible.value = true
  } else if (command === 'profile') {
    profileForm.username = userStore.userInfo?.username || ''
    profileForm.nickname = userStore.userInfo?.nickname || ''
    profileForm.email = userStore.userInfo?.email || ''
    profileForm.phone = userStore.userInfo?.phone || ''
    profileDialogVisible.value = true
  }
}

const handleChangePassword = async () => {
  const valid = await passwordFormRef.value?.validate().catch(() => false)
  if (!valid) return

  changingPassword.value = true
  const success = await userStore.changePassword(passwordForm.oldPassword, passwordForm.newPassword)
  changingPassword.value = false
  
  if (success) {
    passwordDialogVisible.value = false
  }
}

const handleUpdateProfile = async () => {
  updatingProfile.value = true
  const success = await userStore.updateProfile({
    nickname: profileForm.nickname,
    email: profileForm.email,
    phone: profileForm.phone
  })
  updatingProfile.value = false
  
  if (success) {
    profileDialogVisible.value = false
  }
}

onMounted(() => {
  appStore.fetchStats()
})
</script>

<style scoped>
.app-container { min-height: 100vh; }
.sidebar { 
  background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%); 
  min-height: 100vh; 
  display: flex; 
  flex-direction: column; 
}
.logo { padding: 24px 20px; display: flex; align-items: center; gap: 12px; border-bottom: 1px solid rgba(255,255,255,0.1); }
.logo-text { color: #fff; font-size: 18px; font-weight: 600; background: linear-gradient(90deg, #667eea, #764ba2); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.menu { flex: 1; border-right: none; padding-top: 16px; }
.menu :deep(.el-menu-item) { height: 50px; line-height: 50px; margin: 4px 12px; border-radius: 8px; }
.menu :deep(.el-menu-item:hover) { background-color: rgba(102, 126, 234, 0.1) !important; }
.menu :deep(.el-menu-item.is-active) { background: linear-gradient(90deg, rgba(102, 126, 234, 0.2), transparent) !important; }

/* 用户信息区域 */
.user-section {
  padding: 12px;
  border-top: 1px solid rgba(255,255,255,0.1);
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background-color 0.3s;
}

.user-info:hover {
  background-color: rgba(102, 126, 234, 0.15);
}

.user-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.user-name {
  color: #fff;
  font-size: 14px;
  font-weight: 500;
}

.user-role {
  color: rgba(255,255,255,0.5);
  font-size: 12px;
}

.dropdown-icon {
  color: rgba(255,255,255,0.5);
  font-size: 12px;
}

.sidebar-footer { padding: 16px; text-align: center; color: rgba(255,255,255,0.5); font-size: 12px; border-top: 1px solid rgba(255,255,255,0.1); }
.sidebar-footer .version { margin-top: 4px; opacity: 0.7; }
.main-content { background: #f5f7fa; padding: 24px; min-height: 100vh; }
</style>
