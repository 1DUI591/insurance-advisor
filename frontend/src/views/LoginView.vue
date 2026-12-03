<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const mode = ref<'login' | 'register'>('login')
const submitting = ref(false)
const formRef = ref<FormInstance>()
const form = reactive({ username: '', password: '', confirm: '' })

const isLogin = computed(() => mode.value === 'login')

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 30, message: '用户名长度应为 3-30 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度应为 6-64 个字符', trigger: 'blur' },
  ],
  confirm: [
    {
      validator: (_rule, value, callback) => {
        if (!isLogin.value && value !== form.password) {
          callback(new Error('两次输入的密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
}

function switchMode(next: 'login' | 'register'): void {
  mode.value = next
  formRef.value?.clearValidate()
}

async function submit(): Promise<void> {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) {
    return
  }
  submitting.value = true
  try {
    if (isLogin.value) {
      await auth.login(form.username, form.password)
      ElMessage.success('登录成功')
    } else {
      await auth.register(form.username, form.password)
      ElMessage.success('注册成功，已自动登录')
    }
    const redirect =
      typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/')
        ? route.query.redirect
        : '/shop'
    await router.replace(redirect)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '操作失败，请稍后重试')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-brand">
        <span class="auth-logo">保</span>
        <h1>保险顾问</h1>
        <p>登录后可保存聊天记录、管理投保订单</p>
      </div>

      <div class="auth-switch">
        <button
          type="button"
          class="auth-switch-item"
          :class="{ active: isLogin }"
          @click="switchMode('login')"
        >
          登录
        </button>
        <button
          type="button"
          class="auth-switch-item"
          :class="{ active: !isLogin }"
          @click="switchMode('register')"
        >
          注册
        </button>
      </div>

      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent>
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="form.username"
            placeholder="3-30 位字母、数字、下划线或中文"
            autocomplete="username"
          />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            placeholder="至少 6 位"
            :autocomplete="isLogin ? 'current-password' : 'new-password'"
            @keydown.enter="submit"
          />
        </el-form-item>
        <el-form-item v-if="!isLogin" label="确认密码" prop="confirm">
          <el-input
            v-model="form.confirm"
            type="password"
            show-password
            placeholder="再次输入密码"
            autocomplete="new-password"
            @keydown.enter="submit"
          />
        </el-form-item>

        <el-button type="primary" class="auth-submit" :loading="submitting" @click="submit">
          {{ isLogin ? '登录' : '注册并登录' }}
        </el-button>
      </el-form>

      <p class="auth-hint">商品可免登录浏览；登录后聊天记录与订单按账号隔离。</p>
    </div>
  </div>
</template>
