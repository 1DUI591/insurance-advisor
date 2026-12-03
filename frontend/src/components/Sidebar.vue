<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  ChatDotRound,
  ChatLineRound,
  Document,
  Plus,
  ShoppingBag,
  Tickets,
} from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'
import { useChatStore } from '../stores/chat'

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()
const auth = useAuthStore()

const isChat = computed(() => route.path === '/chat')

const navItems = [
  { path: '/chat', label: 'AI保险助手', icon: ChatLineRound },
  { path: '/shop', label: '保险商城', icon: ShoppingBag },
  { path: '/orders', label: '我的订单', icon: Tickets },
  { path: '/documents', label: '资料管理', icon: Document },
]

onMounted(() => {
  if (auth.isAuthenticated) {
    chatStore.loadSessions().catch(() => undefined)
  }
})

function ensureLogin(redirect: string): boolean {
  if (auth.isAuthenticated) {
    return true
  }
  void router.push({ path: '/login', query: { redirect } })
  return false
}

function startNewChat(): void {
  if (!ensureLogin('/chat')) {
    return
  }
  chatStore.newSession()
  void router.push('/chat')
}

async function selectSession(sessionId: number): Promise<void> {
  if (!ensureLogin('/chat')) {
    return
  }
  try {
    await chatStore.selectSession(sessionId)
    await router.push('/chat')
  } catch {
    // 历史会话加载失败时忽略
  }
}

function handleLogin(): void {
  void router.push({ path: '/login', query: { redirect: route.fullPath } })
}

function handleLogout(): void {
  auth.logout()
  void router.push('/shop')
}
</script>

<template>
  <aside class="sidebar">
    <div class="sidebar-brand">
      <span class="brand-logo">保</span>
      <div>
        <div class="brand-name">保险顾问</div>
        <div class="brand-sub">AI Insurance Advisor</div>
      </div>
    </div>

    <button class="new-chat-button" type="button" @click="startNewChat">
      <el-icon><Plus /></el-icon>
      <span>新建对话</span>
    </button>

    <nav class="sidebar-nav">
      <RouterLink
        v-for="item in navItems"
        :key="item.path"
        :to="item.path"
        class="sidebar-nav-item"
        :class="{
          active:
            route.path === item.path ||
            (item.path === '/shop' && route.path.startsWith('/shop')),
        }"
      >
        <el-icon><component :is="item.icon" /></el-icon>
        <span>{{ item.label }}</span>
      </RouterLink>
    </nav>

    <div v-if="isChat" class="sidebar-sessions">
      <div class="sidebar-section-title">历史对话</div>
      <div class="session-list">
        <button
          v-for="item in chatStore.sessions"
          :key="item.id"
          type="button"
          class="session-item"
          :class="{ active: chatStore.currentSessionId === item.id }"
          @click="selectSession(item.id)"
        >
          <el-icon><ChatDotRound /></el-icon>
          <span class="session-title">{{ item.title }}</span>
        </button>
        <p v-if="!chatStore.sessions.length" class="session-empty">暂无对话</p>
      </div>
    </div>

    <div class="sidebar-user">
      <template v-if="auth.isAuthenticated">
        <span class="user-avatar">{{ auth.displayName.slice(0, 1).toUpperCase() }}</span>
        <span class="user-name">{{ auth.displayName }}</span>
        <button type="button" class="user-action" @click="handleLogout">退出</button>
      </template>
      <button v-else type="button" class="login-button" @click="handleLogin">登录 / 注册</button>
    </div>

    <div class="sidebar-footer">
      <el-tag type="warning" effect="dark" size="small">演示数据 · 非真实产品</el-tag>
    </div>
  </aside>
</template>
